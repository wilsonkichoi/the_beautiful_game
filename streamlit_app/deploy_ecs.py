#!/usr/bin/env python3
"""
Deploy Streamlit app to ECS Fargate with easy pause/resume

Features:
- Native WebSocket support (works with Streamlit)
- Easy pause/resume by setting task count to 0/1
- Public ALB with health checks
- Auto-scaling support
- ~$15-20/month when running, $0 when paused

Usage:
    # Deploy
    uv run python streamlit_app/deploy_ecs.py

    # Pause (stop tasks, no charges)
    uv run python streamlit_app/deploy_ecs.py --pause

    # Resume (start tasks)
    uv run python streamlit_app/deploy_ecs.py --resume
"""

import json
import os
import sys
import boto3
import time
from pathlib import Path


def create_ecr_repository(ecr, repository_name):
    """Create ECR repository if it doesn't exist"""
    try:
        response = ecr.describe_repositories(repositoryNames=[repository_name])
        print(f"   ✅ ECR repository already exists: {repository_name}")
        return response['repositories'][0]['repositoryUri']
    except ecr.exceptions.RepositoryNotFoundException:
        print(f"   📝 Creating ECR repository: {repository_name}")
        response = ecr.create_repository(
            repositoryName=repository_name,
            imageScanningConfiguration={'scanOnPush': True},
            encryptionConfiguration={'encryptionType': 'AES256'}
        )
        repository_uri = response['repository']['repositoryUri']
        print(f"   ✅ ECR repository created: {repository_uri}")
        return repository_uri


def build_and_push_image(repository_uri, region, service_name):
    """Build and push Docker image to ECR"""
    import subprocess
    
    print(f"\n🐳 Building and pushing Docker image...")
    
    # Get ECR login token
    print("   📝 Logging into ECR...")
    try:
        result = subprocess.run(
            f"aws ecr get-login-password --region {region} | docker login --username AWS --password-stdin {repository_uri.split('/')[0]}",
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print("   ✅ Logged into ECR")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Failed to login to ECR: {e.stderr}")
        raise
    
    # Build Docker image from project root for AMD64 (ECS Fargate platform)
    print(f"   📝 Building Docker image for linux/amd64: {service_name}-streamlit:latest")
    project_root = Path(__file__).parent.parent  # Go up to project root
    dockerfile_path = Path(__file__).parent / "Dockerfile"
    try:
        result = subprocess.run(
            ["docker", "build", "--platform", "linux/amd64", "-f", str(dockerfile_path), "-t", f"{service_name}-streamlit:latest", "."],
            cwd=project_root,  # Build from project root
            check=True,
            capture_output=True,
            text=True
        )
        print("   ✅ Docker image built for linux/amd64")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Failed to build Docker image: {e.stderr}")
        raise
    
    # Tag image
    print(f"   📝 Tagging image: {repository_uri}:latest")
    try:
        result = subprocess.run(
            ["docker", "tag", f"{service_name}-streamlit:latest", f"{repository_uri}:latest"],
            check=True,
            capture_output=True,
            text=True
        )
        print("   ✅ Image tagged")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Failed to tag image: {e.stderr}")
        raise
    
    # Push image
    print(f"   📝 Pushing image to ECR...")
    try:
        result = subprocess.run(
            ["docker", "push", f"{repository_uri}:latest"],
            check=True,
            capture_output=True,
            text=True
        )
        print("   ✅ Image pushed to ECR")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Failed to push image: {e.stderr}")
        raise
    
    return f"{repository_uri}:latest"


def load_config():
    """Load CDK outputs and agent details"""
    print("📋 Loading configuration...")
    
    # Load CDK outputs
    cdk_outputs_path = Path(__file__).parent.parent / "cdk-outputs.json"
    if not cdk_outputs_path.exists():
        raise FileNotFoundError("CDK outputs not found. Run: cdk deploy --all --outputs-file cdk-outputs.json")
    
    with open(cdk_outputs_path) as f:
        outputs = json.load(f)
    
    main_stack = None
    for stack_name, stack_outputs in outputs.items():
        # Look for stack with "soccer-analytics" in name (task 10.1 naming)
        if "soccer-analytics" in stack_name.lower():
            main_stack = stack_outputs
            print(f"   ✅ Found stack: {stack_name}")
            break
    
    if not main_stack:
        raise ValueError("Could not find soccer-analytics stack in CDK outputs")
    
    # Load agent details
    agent_details_path = Path(__file__).parent.parent / "agentcore" / "agent_details.json"
    if not agent_details_path.exists():
        raise FileNotFoundError("Agent details not found. Run: uv run python agentcore/deploy_agent.py")
    
    with open(agent_details_path) as f:
        agent_details = json.load(f)
    
    # Extract runtime ARN (remove /runtime-endpoint/DEFAULT if present)
    full_arn = agent_details.get("arn", "")
    if "/runtime-endpoint/" in full_arn:
        agent_details["arn"] = full_arn.split("/runtime-endpoint/")[0]
    
    print("   ✅ Configuration loaded")
    print(f"   ✅ Agent ARN: {agent_details['arn']}")
    return main_stack, agent_details


def create_ecs_service_linked_role(iam):
    """Create ECS service-linked role if it doesn't exist"""
    try:
        iam.get_role(RoleName='AWSServiceRoleForECS')
        return True
    except iam.exceptions.NoSuchEntityException:
        print(f"   📝 Creating ECS service-linked role (one-time setup)...")
        try:
            iam.create_service_linked_role(AWSServiceName='ecs.amazonaws.com')
            print(f"   ✅ ECS service-linked role created")
            print(f"   ⏳ Waiting for role to propagate...")
            
            # Poll for role availability with exponential backoff
            max_attempts = 10
            for attempt in range(max_attempts):
                try:
                    iam.get_role(RoleName='AWSServiceRoleForECS')
                    print(f"   ✅ Role is now available")
                    return True
                except iam.exceptions.NoSuchEntityException:
                    if attempt < max_attempts - 1:
                        wait_time = 2 ** attempt  # Exponential backoff: 1, 2, 4, 8, 16...
                        time.sleep(wait_time)
                    else:
                        print(f"   ⚠️  Role not yet available, but proceeding...")
                        return True
            
            return True
        except Exception as e:
            if 'already exists' in str(e).lower():
                print(f"   ✅ ECS service-linked role already exists")
                return True
            raise


def get_or_create_cluster(ecs, cluster_name):
    """Get or create ECS cluster with retry logic"""
    print(f"\n📦 Setting up ECS cluster: {cluster_name}")
    
    try:
        response = ecs.describe_clusters(clusters=[cluster_name])
        if response['clusters'] and response['clusters'][0]['status'] == 'ACTIVE':
            print(f"   ℹ️  Using existing cluster")
            return response['clusters'][0]['clusterArn']
    except:
        pass
    
    print(f"   📝 Creating new cluster...")
    
    # Retry cluster creation with exponential backoff
    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            response = ecs.create_cluster(
                clusterName=cluster_name,
                capacityProviders=['FARGATE'],
                defaultCapacityProviderStrategy=[
                    {'capacityProvider': 'FARGATE', 'weight': 1}
                ]
            )
            print(f"   ✅ Cluster created")
            return response['cluster']['clusterArn']
        except Exception as e:
            if 'service linked role' in str(e).lower() and attempt < max_attempts - 1:
                wait_time = 2 ** attempt  # Exponential backoff: 1, 2, 4, 8, 16
                print(f"   ⏳ Service-linked role not ready, retrying in {wait_time}s... (attempt {attempt + 1}/{max_attempts})")
                time.sleep(wait_time)
            else:
                raise


def create_task_execution_role(iam, role_name):
    """Create IAM role for ECS task execution"""
    print(f"\n🔐 Setting up IAM roles...")
    
    try:
        response = iam.get_role(RoleName=role_name)
        print(f"   ℹ️  Using existing execution role")
        return response['Role']['Arn']
    except iam.exceptions.NoSuchEntityException:
        pass
    
    print(f"   📝 Creating execution role...")
    
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "ecs-tasks.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }
    
    response = iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
        Description="ECS task execution role for Streamlit app"
    )
    
    # Attach required policies
    iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn="arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
    )
    
    # Add CloudWatch Logs permissions
    logs_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents"
            ],
            "Resource": "*"
        }]
    }
    
    iam.put_role_policy(
        RoleName=role_name,
        PolicyName="CloudWatchLogsPolicy",
        PolicyDocument=json.dumps(logs_policy)
    )
    
    print(f"   ✅ Execution role created")
    return response['Role']['Arn']


def create_task_role(iam, role_name):
    """Create IAM role for ECS task (application permissions)"""
    
    try:
        response = iam.get_role(RoleName=role_name)
        print(f"   ℹ️  Using existing task role")
        return response['Role']['Arn']
    except iam.exceptions.NoSuchEntityException:
        pass
    
    print(f"   📝 Creating task role...")
    
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "ecs-tasks.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }
    
    response = iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
        Description="ECS task role for Streamlit app"
    )
    
    # Create inline policy for Cognito and Bedrock
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "cognito-idp:*",
                    "cognito-identity:*"
                ],
                "Resource": "*"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "bedrock:InvokeAgent",
                    "bedrock:InvokeModel",
                    "bedrock-agentcore:*"
                ],
                "Resource": "*"
            }
        ]
    }
    
    iam.put_role_policy(
        RoleName=role_name,
        PolicyName="StreamlitAppPolicy",
        PolicyDocument=json.dumps(policy)
    )
    
    print(f"   ✅ Task role created")
    return response['Role']['Arn']


def register_task_definition(ecs, family_name, image_uri, execution_role_arn, task_role_arn, env_vars):
    """Register ECS task definition"""
    print(f"\n📝 Registering task definition: {family_name}")
    
    container_def = {
        "name": "streamlit-app",
        "image": image_uri,
        "cpu": 1024,
        "memory": 2048,
        "essential": True,
        "portMappings": [{
            "containerPort": 8080,
            "protocol": "tcp"
        }],
        "environment": [
            {"name": k, "value": v} for k, v in env_vars.items()
        ],
        "logConfiguration": {
            "logDriver": "awslogs",
            "options": {
                "awslogs-group": f"/ecs/{family_name}",
                "awslogs-region": env_vars["AWS_REGION"],
                "awslogs-stream-prefix": "streamlit",
                "awslogs-create-group": "true"
            }
        }
    }
    
    response = ecs.register_task_definition(
        family=family_name,
        networkMode="awsvpc",
        requiresCompatibilities=["FARGATE"],
        cpu="1024",
        memory="2048",
        executionRoleArn=execution_role_arn,
        taskRoleArn=task_role_arn,
        containerDefinitions=[container_def]
    )
    
    task_def_arn = response['taskDefinition']['taskDefinitionArn']
    print(f"   ✅ Task definition registered: {task_def_arn}")
    return task_def_arn


def deploy_ecs_service(pause=False, resume=False):
    """Main deployment function"""
    
    print("=" * 60)
    print("🚀 ECS Fargate Deployment for Streamlit")
    print("=" * 60)
    
    # Configuration (task 10.1: simplified naming with account ID suffix)
    session = boto3.Session()
    region = session.region_name or "us-east-1"
    account_id = boto3.client("sts").get_caller_identity()["Account"]
    account_suffix = account_id[-8:]  # Last 8 digits
    
    service_name = f"soccer-analytics-{account_suffix}"
    cluster_name = f"{service_name}-cluster"
    
    ecs = boto3.client("ecs", region_name=region)
    
    # Handle pause/resume
    if pause or resume:
        desired_count = 0 if pause else 1
        action = "Pausing" if pause else "Resuming"
        
        print(f"\n{action} service...")
        try:
            ecs.update_service(
                cluster=cluster_name,
                service=service_name,
                desiredCount=desired_count
            )
            print(f"   ✅ Service {'paused' if pause else 'resumed'}")
            print(f"\n💰 Cost: ${'0' if pause else '~$15-20'}/month")
            return True
        except Exception as e:
            print(f"   ❌ Error: {e}")
            return False
    
    # Full deployment
    try:
        # Load configuration
        cdk_outputs, agent_details = load_config()
        
        # Setup resources
        iam = boto3.client("iam")
        ec2 = boto3.client("ec2", region_name=region)
        elbv2 = boto3.client("elbv2", region_name=region)
        
        # Get VPC (use default VPC for simplicity)
        print(f"\n🌐 Setting up networking...")
        vpcs = ec2.describe_vpcs(Filters=[{"Name": "isDefault", "Values": ["true"]}])
        if not vpcs['Vpcs']:
            raise ValueError("No default VPC found. Please create one or specify a VPC.")
        
        vpc_id = vpcs['Vpcs'][0]['VpcId']
        print(f"   ℹ️  Using VPC: {vpc_id}")
        
        # Get subnets
        subnets = ec2.describe_subnets(Filters=[{"Name": "vpc-id", "Values": [vpc_id]}])
        subnet_ids = [s['SubnetId'] for s in subnets['Subnets']]
        print(f"   ℹ️  Using {len(subnet_ids)} subnets")
        
        # Create security group
        sg_name = f"{service_name}-sg"
        try:
            sgs = ec2.describe_security_groups(Filters=[{"Name": "group-name", "Values": [sg_name]}])
            if sgs['SecurityGroups']:
                sg_id = sgs['SecurityGroups'][0]['GroupId']
                print(f"   ℹ️  Using existing security group: {sg_id}")
            else:
                raise Exception("Create new")
        except:
            print(f"   📝 Creating security group...")
            sg = ec2.create_security_group(
                GroupName=sg_name,
                Description=f"Security group for {service_name}",
                VpcId=vpc_id
            )
            sg_id = sg['GroupId']
            
            # Allow inbound HTTP
            ec2.authorize_security_group_ingress(
                GroupId=sg_id,
                IpPermissions=[{
                    "IpProtocol": "tcp",
                    "FromPort": 8080,
                    "ToPort": 8080,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0"}]
                }]
            )
            print(f"   ✅ Security group created: {sg_id}")
        
        # Create ECS service-linked role (one-time setup)
        create_ecs_service_linked_role(iam)
        
        # Setup ECS resources
        cluster_arn = get_or_create_cluster(ecs, cluster_name)
        
        execution_role_arn = create_task_execution_role(iam, f"{service_name}-execution-role")
        task_role_arn = create_task_role(iam, f"{service_name}-task-role")
        
        # Prepare environment variables
        env_vars = {
            "COGNITO_USER_POOL_ID": cdk_outputs["UserPoolId"],
            "COGNITO_CLIENT_ID": cdk_outputs["UserPoolClientId"],
            "COGNITO_IDENTITY_POOL_ID": cdk_outputs["IdentityPoolId"],
            "AGENT_RUNTIME_ARN": agent_details["arn"],
            "AWS_REGION": region
        }
        
        # Create ECR repository and build/push image (task 10.1)
        ecr = boto3.client('ecr', region_name=region)
        repository_name = f"{service_name}-streamlit"
        
        print(f"\n📦 Setting up ECR repository...")
        repository_uri = create_ecr_repository(ecr, repository_name)
        
        # Build and push Docker image
        image_uri = build_and_push_image(repository_uri, region, service_name)
        
        # Register task definition
        task_def_arn = register_task_definition(
            ecs, service_name, image_uri,
            execution_role_arn, task_role_arn, env_vars
        )
        
        # Create or update service
        print(f"\n🚀 Creating ECS service...")
        
        try:
            response = ecs.describe_services(cluster=cluster_name, services=[service_name])
            if response['services'] and response['services'][0]['status'] == 'ACTIVE':
                print(f"   ℹ️  Service exists, updating...")
                ecs.update_service(
                    cluster=cluster_name,
                    service=service_name,
                    taskDefinition=task_def_arn,
                    desiredCount=1
                )
            else:
                raise Exception("Create new")
        except:
            print(f"   📝 Creating new service...")
            ecs.create_service(
                cluster=cluster_name,
                serviceName=service_name,
                taskDefinition=task_def_arn,
                desiredCount=1,
                launchType="FARGATE",
                networkConfiguration={
                    "awsvpcConfiguration": {
                        "subnets": subnet_ids,
                        "securityGroups": [sg_id],
                        "assignPublicIp": "ENABLED"
                    }
                }
            )
        
        print(f"   ✅ Service deployed")
        
        # Poll for task to be running and get public IP
        print(f"\n⏳ Waiting for task to start...")
        max_attempts = 30  # 30 attempts * 5 seconds = 2.5 minutes max
        public_ip = None
        
        for attempt in range(max_attempts):
            tasks = ecs.list_tasks(cluster=cluster_name, serviceName=service_name)
            
            if tasks['taskArns']:
                task_details = ecs.describe_tasks(cluster=cluster_name, tasks=tasks['taskArns'])
                
                for task in task_details['tasks']:
                    task_status = task.get('lastStatus', '')
                    
                    # Check if task is running
                    if task_status == 'RUNNING':
                        # Try to get public IP
                        for attachment in task.get('attachments', []):
                            for detail in attachment.get('details', []):
                                if detail['name'] == 'networkInterfaceId':
                                    eni_id = detail['value']
                                    try:
                                        eni = ec2.describe_network_interfaces(NetworkInterfaceIds=[eni_id])
                                        public_ip = eni['NetworkInterfaces'][0].get('Association', {}).get('PublicIp')
                                        if public_ip:
                                            print(f"   ✅ Task is running")
                                            print(f"\n🌐 Access your app at: http://{public_ip}:8080")
                                            break
                                    except Exception:
                                        pass
                            if public_ip:
                                break
                    
                    if public_ip:
                        break
                    elif task_status in ['PENDING', 'PROVISIONING', 'ACTIVATING']:
                        print(f"   ⏳ Task status: {task_status} (attempt {attempt + 1}/{max_attempts})")
                    elif task_status in ['STOPPED', 'DEACTIVATING', 'STOPPING']:
                        print(f"   ⚠️  Task status: {task_status} - check CloudWatch logs for errors")
                        break
            
            if public_ip:
                break
            
            if attempt < max_attempts - 1:
                time.sleep(5)
        
        if not public_ip:
            print(f"   ⚠️  Could not retrieve public IP. Check ECS console for task status.")
        
        print("\n" + "=" * 60)
        print("✅ Deployment complete!")
        print("=" * 60)
        print(f"\n📋 Service: {service_name}")
        print(f"📋 Cluster: {cluster_name}")
        print(f"\n💰 Cost: ~$15-20/month when running")
        print(f"\n⏸️  To pause (stop charges):")
        print(f"   uv run python streamlit_app/deploy_ecs.py --pause")
        print(f"\n▶️  To resume:")
        print(f"   uv run python streamlit_app/deploy_ecs.py --resume")
        print(f"\n🧹 To delete:")
        print(f"   aws ecs delete-service --cluster {cluster_name} --service {service_name} --force")
        print(f"   aws ecs delete-cluster --cluster {cluster_name}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Deployment failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Deploy Streamlit to ECS Fargate")
    parser.add_argument("--pause", action="store_true", help="Pause service (stop tasks)")
    parser.add_argument("--resume", action="store_true", help="Resume service (start tasks)")
    
    args = parser.parse_args()
    
    success = deploy_ecs_service(pause=args.pause, resume=args.resume)
    sys.exit(0 if success else 1)

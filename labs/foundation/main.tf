terraform {

  required_version = ">= 1.10, < 2.0"
  required_providers {

    aws = {
      source = "hashicorp/aws", version = "~> 6.0"
    }

    tls = {
      source = "hashicorp/tls", version = "~> 4.0"
    }


  }


}

provider "aws" {
  region = var.region
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "name" {

  type    = string
  default = "eks-observability-lab"
  validation {

    condition     = startswith(var.name, "eks-observability-")
    error_message = "Use the workshop prefix eks-observability-."

  }


}

variable "kubernetes_version" {
  type    = string
  default = "1.35"
}

variable "operator_cidr" {

  type        = string
  description = "Your public IPv4 address with /32. Required. No globally open API default."
  validation {

    condition     = can(cidrhost(var.operator_cidr, 0)) && endswith(var.operator_cidr, "/32")
    error_message = "Supply one valid IPv4 /32."

  }


}

variable "instance_type" {
  type    = string
  default = "t3.medium"
}

variable "enable_ssm_node_lab" {
  type    = bool
  default = false
}

variable "retention_days" {
  type    = number
  default = 7
}

variable "tag_amp" {
  type    = bool
  default = true
}
variable "enable_amp" {
  type    = bool
  default = false
}

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {

}

data "aws_partition" "current" {

}

locals {

  tags = {
    Workshop = "eks-observability", ManagedBy = "terraform", Environment = "sandbox", Owner = "workshop-learner"
  }

  log_groups = toset(["/aws/eks/${var.name}/cluster", "/aws/containerinsights/${var.name}/application", "/aws/containerinsights/${var.name}/host", "/aws/containerinsights/${var.name}/dataplane", "/aws/containerinsights/${var.name}/performance"])
  partition  = data.aws_partition.current.partition
  account    = data.aws_caller_identity.current.account_id

}

resource "aws_vpc" "lab" {

  cidr_block           = "10.84.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags = merge(local.tags, {
    Name = var.name
    }
  )

}

resource "aws_subnet" "public" {

  count             = 2
  vpc_id            = aws_vpc.lab.id
  cidr_block        = cidrsubnet(aws_vpc.lab.cidr_block, 8, count.index)
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags = merge(local.tags, {
    Name = "${var.name}-public-${count.index}", "kubernetes.io/role/elb" = "1"
    }
  )

}

resource "aws_subnet" "private" {

  count             = 2
  vpc_id            = aws_vpc.lab.id
  cidr_block        = cidrsubnet(aws_vpc.lab.cidr_block, 8, count.index + 10)
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags = merge(local.tags, {
    Name = "${var.name}-private-${count.index}", "kubernetes.io/role/internal-elb" = "1"
    }
  )

}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
  tags   = local.tags
}

resource "aws_eip" "nat" {
  domain = "vpc"
  tags   = local.tags
}

resource "aws_nat_gateway" "lab" {

  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public[0].id
  depends_on    = [aws_internet_gateway.lab]
  tags          = local.tags

}

resource "aws_route_table" "public" {

  vpc_id = aws_vpc.lab.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.lab.id
  }

  tags = local.tags

}

resource "aws_route_table" "private" {

  vpc_id = aws_vpc.lab.id
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.lab.id
  }

  tags = local.tags

}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

resource "aws_iam_role" "cluster" {

  name = "${var.name}-cluster"
  assume_role_policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Principal = {
        Service = "eks.amazonaws.com"
      },
      Action = "sts:AssumeRole"
      }
    ]
    }
  )
  tags = local.tags

}

resource "aws_iam_role_policy_attachment" "cluster" {
  role       = aws_iam_role.cluster.name
  policy_arn = "arn:${local.partition}:iam::aws:policy/AmazonEKSClusterPolicy"
}

resource "aws_iam_role" "node" {

  name = "${var.name}-node"
  assume_role_policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Principal = {
        Service = "ec2.amazonaws.com"
      },
      Action = "sts:AssumeRole"
      }
    ]
    }
  )
  tags = local.tags

}

resource "aws_iam_role_policy_attachment" "node" {

  for_each   = toset(concat(["AmazonEKSWorkerNodePolicy", "AmazonEC2ContainerRegistryPullOnly", "AmazonEKS_CNI_Policy"], var.enable_ssm_node_lab ? ["AmazonSSMManagedInstanceCore"] : []))
  role       = aws_iam_role.node.name
  policy_arn = "arn:${local.partition}:iam::aws:policy/${each.value}"

}

resource "aws_kms_key" "logs" {

  description             = "Workshop-owned CloudWatch Logs key"
  deletion_window_in_days = 7
  enable_key_rotation     = true
  policy = jsonencode({
    Version = "2012-10-17", Statement = [
      {
        Sid = "AccountAdministration", Effect = "Allow", Principal = {
          AWS = "arn:${local.partition}:iam::${local.account}:root"
        },
        Action = "kms:*", Resource = "*"
      },

      {
        Sid = "CloudWatchLogs", Effect = "Allow", Principal = {
          Service = "logs.${var.region}.amazonaws.com"
        },
        Action = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"], Resource = "*", Condition = {
          ArnLike = {
            "kms:EncryptionContext:aws:logs:arn" = ["arn:${local.partition}:logs:${var.region}:${local.account}:log-group:/aws/eks/${var.name}/*", "arn:${local.partition}:logs:${var.region}:${local.account}:log-group:/aws/containerinsights/${var.name}/*"]
          }

        }

      }

    ]
    }
  )
  tags = local.tags

}

resource "aws_cloudwatch_log_group" "lab" {

  for_each          = local.log_groups
  name              = each.value
  retention_in_days = var.retention_days
  kms_key_id        = aws_kms_key.logs.arn
  tags              = local.tags

}

resource "aws_eks_cluster" "lab" {

  name                      = var.name
  role_arn                  = aws_iam_role.cluster.arn
  version                   = var.kubernetes_version
  enabled_cluster_log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]
  access_config {
    authentication_mode                         = "API_AND_CONFIG_MAP"
    bootstrap_cluster_creator_admin_permissions = true
  }

  vpc_config {

    subnet_ids              = aws_subnet.private[*].id
    endpoint_private_access = true
    endpoint_public_access  = true
    public_access_cidrs     = [var.operator_cidr]

  }

  depends_on = [aws_iam_role_policy_attachment.cluster, aws_cloudwatch_log_group.lab]
  tags       = local.tags

}

resource "aws_launch_template" "nodes" {

  name_prefix = "${var.name}-"
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size           = 30
      volume_type           = "gp3"
      encrypted             = true
      delete_on_termination = true
    }

  }

  tag_specifications {
    resource_type = "instance"
    tags          = local.tags
  }


}

resource "aws_eks_node_group" "lab" {

  cluster_name    = aws_eks_cluster.lab.name
  node_group_name = "observability"
  node_role_arn   = aws_iam_role.node.arn
  subnet_ids      = aws_subnet.private[*].id
  instance_types  = [var.instance_type]
  ami_type        = "AL2023_x86_64_STANDARD"
  scaling_config {
    desired_size = 2
    min_size     = 2
    max_size     = 3
  }

  launch_template {
    id      = aws_launch_template.nodes.id
    version = aws_launch_template.nodes.latest_version
  }

  update_config {
    max_unavailable = 1
  }

  labels = {
    workshop = "eks-observability"
  }

  tags       = local.tags
  depends_on = [aws_iam_role_policy_attachment.node, aws_route_table_association.private]
  lifecycle {
    ignore_changes = [scaling_config[0].desired_size]
  }


}

data "tls_certificate" "oidc" {
  url = aws_eks_cluster.lab.identity[0].oidc[0].issuer
}

resource "aws_iam_openid_connect_provider" "lab" {

  url             = aws_eks_cluster.lab.identity[0].oidc[0].issuer
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = [data.tls_certificate.oidc.certificates[0].sha1_fingerprint]
  tags            = local.tags

}

locals {

  issuer = replace(aws_iam_openid_connect_provider.lab.url, "https://", "")
  identities = {
    fluent_bit = "system:serviceaccount:amazon-cloudwatch:fluent-bit", cloudwatch = "system:serviceaccount:amazon-cloudwatch:cloudwatch-agent", adot = "system:serviceaccount:observability:adot", prometheus = "system:serviceaccount:observability:prometheus", autoscaler = "system:serviceaccount:kube-system:cluster-autoscaler"
  }


}

resource "aws_iam_role" "collector" {

  for_each = local.identities
  name     = "${var.name}-${replace(each.key, "_", "-")}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Principal = {
        Federated = aws_iam_openid_connect_provider.lab.arn
      },
      Action = "sts:AssumeRoleWithWebIdentity", Condition = {
        StringEquals = {
          "${local.issuer}:aud" = "sts.amazonaws.com", "${local.issuer}:sub" = each.value
        }

      }

      }
    ]
    }
  )
  tags = local.tags

}

resource "aws_iam_role_policy" "fluent_bit" {

  role = aws_iam_role.collector["fluent_bit"].id
  policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"], Resource = [for suffix in ["application", "host", "dataplane"] : "arn:${local.partition}:logs:${var.region}:${local.account}:log-group:/aws/containerinsights/${var.name}/${suffix}:*"]
      }
    ]
    }
  )

}

resource "aws_iam_role_policy_attachment" "cw" {

  role       = aws_iam_role.collector["cloudwatch"].name
  policy_arn = "arn:${local.partition}:iam::aws:policy/CloudWatchAgentServerPolicy"

}

resource "aws_iam_role_policy" "adot" {

  role = aws_iam_role.collector["adot"].id
  policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Action = ["xray:PutTraceSegments", "xray:PutTelemetryRecords"], Resource = "*"
      }
    ]
    }
  )

}

resource "aws_prometheus_workspace" "lab" {
  count = var.enable_amp ? 1 : 0
  alias = var.name
  tags  = var.tag_amp ? local.tags : {}
}

resource "aws_iam_role_policy" "prometheus" {

  count = var.enable_amp ? 1 : 0
  role  = aws_iam_role.collector["prometheus"].id
  policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Action = ["aps:RemoteWrite", "aps:QueryMetrics", "aps:GetSeries", "aps:GetLabels", "aps:GetMetricMetadata"], Resource = aws_prometheus_workspace.lab[0].arn
      }
    ]
    }
  )

}

resource "aws_iam_role_policy" "autoscaler" {

  role = aws_iam_role.collector["autoscaler"].id
  policy = jsonencode({
    Version = "2012-10-17", Statement = [
      {
        Effect = "Allow", Action = ["autoscaling:DescribeAutoScalingGroups", "autoscaling:DescribeAutoScalingInstances", "autoscaling:DescribeLaunchConfigurations", "autoscaling:DescribeScalingActivities", "autoscaling:DescribeTags", "ec2:DescribeImages", "ec2:DescribeInstanceTypes", "ec2:DescribeLaunchTemplateVersions", "ec2:GetInstanceTypesFromInstanceRequirements", "eks:DescribeNodegroup"], Resource = "*"
      },

      {
        Effect = "Allow", Action = ["autoscaling:SetDesiredCapacity", "autoscaling:TerminateInstanceInAutoScalingGroup"], Resource = "*", Condition = {
          StringEquals = {
            "autoscaling:ResourceTag/k8s.io/cluster-autoscaler/enabled" = "true", "autoscaling:ResourceTag/k8s.io/cluster-autoscaler/${var.name}" = "owned"
          }

        }

      }

    ]
    }
  )

}

resource "aws_autoscaling_group_tag" "ca" {

  for_each = {
    "k8s.io/cluster-autoscaler/enabled" = "true", "k8s.io/cluster-autoscaler/${var.name}" = "owned"
  }

  autoscaling_group_name = aws_eks_node_group.lab.resources[0].autoscaling_groups[0].name
  tag {
    key                 = each.key
    value               = each.value
    propagate_at_launch = false
  }


}

resource "aws_ecr_repository" "app" {
  name                 = var.name
  force_delete         = false
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }

  tags = local.tags
}

output "cluster_name" {
  value = aws_eks_cluster.lab.name
}

output "region" {
  value = var.region
}

output "roles" {
  value = {
    for k, r in aws_iam_role.collector : k => r.arn
  }

}

output "repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "amp_endpoint" {
  value = try(aws_prometheus_workspace.lab[0].prometheus_endpoint, "")
}

output "asg_name" {
  value = aws_eks_node_group.lab.resources[0].autoscaling_groups[0].name
}

output "log_groups" {
  value = sort(tolist(local.log_groups))
}


module "vpc" {
  source = "../../modules/vpc"

  project_name      = var.project_name
  availability_zone = var.availability_zone
}

module "security_group" {
  source = "../../modules/security_group"

  project_name = var.project_name
  vpc_id       = module.vpc.vpc_id
  my_ip        = var.my_ip
}

module "ec2" {
  source = "../../modules/ec2"

  project_name       = var.project_name
  instance_type      = var.instance_type
  subnet_id          = module.vpc.public_subnet_id
  security_group_id  = module.security_group.security_group_id
  key_pair_name      = var.key_pair_name
}

module "cloudwatch" {
  source = "../../modules/cloudwatch"

  project_name = var.project_name
  instance_id  = module.ec2.instance_id
  alert_email  = var.alert_email
}

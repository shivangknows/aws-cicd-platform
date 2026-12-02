output "ec2_public_ip" {
  value = module.ec2.public_ip
}

output "ecr_repository_url" {
  value = module.ec2.ecr_repository_url
}

output "private_key_path" {
  value = module.ec2.private_key_path
}

output "ssh_command" {
  value = "ssh -i ${module.ec2.private_key_path} ec2-user@${module.ec2.public_ip}"
}

output "app_url" {
  value = "http://${module.ec2.public_ip}:8501"
}

output "sns_topic_arn" {
  value = module.cloudwatch.sns_topic_arn
}

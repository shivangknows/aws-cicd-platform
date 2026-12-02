output "instance_id" {
  value = aws_instance.app.id
}

output "public_ip" {
  value = aws_instance.app.public_ip
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "private_key_path" {
  value = local_file.private_key.filename
}

output "iam_role_name" {
  value = aws_iam_role.app_host.name
}

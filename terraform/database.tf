resource "aws_db_subnet_group" "main" {
  name       = "observeiq-db-subnet-group"
  subnet_ids = [aws_subnet.private_1.id, aws_subnet.private_2.id]

  tags = {
    Name = "observeiq-db-subnet-group"
  }
}

resource "aws_db_instance" "postgres" {
  identifier        = "observeiq-postgres"
  engine            = "postgres"
  engine_version    = "15"
  instance_class    = var.db_instance_class
  allocated_storage = 20
  storage_encrypted = true

  db_name  = "observeiq"
  username = "observeiq"
  password = random_password.db_password.result

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.database.id]

  backup_retention_period = 7
  backup_window           = "03:00-04:00"
  maintenance_window      = "mon:04:00-mon:05:00"

  skip_final_snapshot       = true
  final_snapshot_identifier = "observeiq-final-${formatdate("YYYYMMDD", timestamp())}"

  tags = {
    Name = "observeiq-postgres"
  }
}

resource "random_password" "db_password" {
  length  = 32
  special = false
}

resource "aws_security_group" "database" {
  name        = "observeiq-database-sg"
  description = "Security group for RDS PostgreSQL"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.ecs.id]
  }

  tags = {
    Name = "observeiq-database-sg"
  }
}
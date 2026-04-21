resource "aws_elasticache_subnet_group" "main" {
  name       = "observeiq-redis-subnet-group"
  subnet_ids = [aws_subnet.private_1.id, aws_subnet.private_2.id]
}

resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "observeiq-redis"
  engine               = "redis"
  engine_version       = "7"
  node_type            = var.redis_node_type
  num_cache_nodes      = 2
  parameter_group_name = "default.redis7"
  port                 = 6379
  security_group_ids   = [aws_security_group.redis.id]
  subnet_group_name    = aws_elasticache_subnet_group.main.name

  tags = {
    Name = "observeiq-redis"
  }
}

resource "random_password" "redis_password" {
  length  = 32
  special = false
}

resource "aws_security_group" "redis" {
  name        = "observeiq-redis-sg"
  description = "Security group for ElastiCache Redis"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.ecs.id]
  }

  tags = {
    Name = "observeiq-redis-sg"
  }
}
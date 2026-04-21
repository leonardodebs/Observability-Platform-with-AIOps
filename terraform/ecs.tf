resource "aws_ecs_cluster" "main" {
  name = "observeiq-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = {
    Name = "observeiq-cluster"
  }
}

resource "aws_ecs_task_definition" "api" {
  family                   = "observeiq-api"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"

  volume {
    name      = "tmp"
    host_path = "/tmp"
  }

  container_definitions = jsonencode([
    {
      name      = "observeiq-api"
      image     = "${var.ecr_registry}/observeiq-api:${var.image_tag}"
      essential = true
      portMappings = [
        {
          containerPort = 8000
          protocol      = "tcp"
        }
      ]
      environment = [
        { name = "DATABASE_URL", value = "postgresql://observeiq:${random_password.db_password.result}@${aws_db_instance.postgres.endpoint}:5432/observeiq" },
        { name = "REDIS_URL", value = "redis://:${random_password.redis_password.result}@${aws_elasticache_cluster.redis.primary_endpoint_address}:6379" },
        { name = "AWS_REGION", value = var.aws_region }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"  = "/ecs/observeiq-api"
          "awslogs-region" = var.aws_region
          "awslogs-stream-prefix" : "ecs"
        }
      }
    }
  ])
}

resource "aws_ecs_task_definition" "dashboard" {
  family                   = "observeiq-dashboard"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"

  container_definitions = jsonencode([
    {
      name      = "observeiq-dashboard"
      image     = "${var.ecr_registry}/observeiq-dashboard:${var.image_tag}"
      essential = true
      portMappings = [
        {
          containerPort = 3000
          protocol      = "tcp"
        }
      ]
      environment = [
        { name = "VITE_API_URL", value = "http://${aws_lb.main.dns_name}" }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"  = "/ecs/observeiq-dashboard"
          "awslogs-region" = var.aws_region
          "awslogs-stream-prefix" : "ecs"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "api" {
  name            = "observeiq-api"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = [aws_subnet.private_1.id, aws_subnet.private_2.id]
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "observeiq-api"
    container_port   = 8000
  }

  depends_on = [aws_lb_listener.api]

  deployment_controller {
    type = "CODE_DEPLOY_BLUE_GREEN"
  }
}

resource "aws_ecs_service" "dashboard" {
  name            = "observeiq-dashboard"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.dashboard.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = [aws_subnet.private_1.id, aws_subnet.private_2.id]
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.dashboard.arn
    container_name   = "observeiq-dashboard"
    container_port   = 3000
  }

  depends_on = [aws_lb_listener.dashboard]
}
resource "aws_s3_bucket" "terraform_state" {
  bucket = "observeiq-terraform-state"

  versioning {
    enabled = true
  }

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        sse_algorithm = "AES256"
      }
    }
  }

  tags = {
    Name = "observeiq-terraform-state"
  }
}

resource "aws_dynamodb_table" "terraform_locks" {
  name         = "observeiq-terraform-locks"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "LockID"

  attribute {
    name = "LockID"
    type = "S"
  }

  tags = {
    Name = "observeiq-terraform-locks"
  }
}
#!/usr/bin/env bash
set -euo pipefail
source scripts/env.sh
repo=$(python3 -c 'import json;print(json.load(open(".local/outputs.json"))["repository_url"]["value"])')
registry="${repo%%/*}"
# Keep the ECR credential outside the user's normal Docker config.
export DOCKER_CONFIG="$PWD/.local/docker-auth"
mkdir -p "$DOCKER_CONFIG"
trap 'rm -f "$DOCKER_CONFIG/config.json"' EXIT
aws ecr get-login-password | docker login --username AWS --password-stdin "$registry"
tag="lab-$(date -u +%Y%m%d%H%M%S)"
docker build --platform linux/amd64 -t "$repo:$tag" labs/app
docker push "$repo:$tag"
digest=$(aws ecr describe-images --repository-name "$CLUSTER_NAME" --image-ids imageTag="$tag" --query 'imageDetails[0].imageDigest' --output text)
printf '%s@%s\n' "$repo" "$digest" > .local/image.txt
python3 scripts/render.py

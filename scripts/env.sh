# Source from repository root in every new shell. AWS credentials remain in your normal provider chain.
export AWS_PROFILE="${AWS_PROFILE:-guru}"
export AWS_REGION="${AWS_REGION:-us-east-1}"
export AWS_DEFAULT_REGION="$AWS_REGION"
export AWS_STS_REGIONAL_ENDPOINTS=regional
export KUBECONFIG="$PWD/.local/kubeconfig"
export PATH="$PWD/.local/bin:$PWD/.local/venv/bin:$PATH"
mkdir -p .local
chmod 700 .local
if [ -f .local/outputs.json ]; then
  export CLUSTER_NAME="$(python3 -c 'import json;print(json.load(open(".local/outputs.json"))["cluster_name"]["value"])')"
fi

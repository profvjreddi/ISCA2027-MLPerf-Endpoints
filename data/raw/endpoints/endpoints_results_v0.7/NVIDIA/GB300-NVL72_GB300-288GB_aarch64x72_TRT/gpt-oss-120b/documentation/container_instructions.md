To create an endpoints-client container image for a given SHA, please follow the steps below:

### Environment variables
First set up the following variables for your target registry (github/docker/gitlab etc):
```
export REGISTRY=registry.gitlab.com #replace with your registry url
export IMAGE=$REGISTRY/<IMAGE_PATH>/inference-endpoint # leaf name should be `inference-endpoint` to match the slurm_env.yaml pins
export USERNAME=<YOUR_REPO_USERNAME>
export GITLAB_TOKEN=<YOUR_REPO_TOKEN>
```


### Select SHA and platform:
Select the appropriate SHA and platform (the GB200/GB300 targets are aarch64-only, so use `linux/arm64`):
```
export ENDPOINTS_REF="bbc8697385c312691a2121582c124c4da5a6682d" # current release/v0.5
export PLATFORM=linux/arm64
```

### Build and push
Checkout the SHA in a temporary directory, and build the container image.
```
export SHORT_SHA=${ENDPOINTS_REF:0:8}
git clone https://github.com/mlcommons/endpoints.git
cd endpoints
git checkout "$ENDPOINTS_REF"
git rev-parse HEAD

echo "$GITLAB_TOKEN" | docker login "$REGISTRY" -u $USERNAME --password-stdin
docker buildx create --use --name nvbuilder 2>/dev/null || docker buildx use nvbuilder
docker buildx build --no-cache \
  --platform "$PLATFORM" \
  -f scripts/Dockerfile.dev \
  -t "$IMAGE:$SHORT_SHA" \
  -t "$IMAGE:$ENDPOINTS_REF" \
  --push \
  .

docker buildx imagetools inspect "$IMAGE:$SHORT_SHA"
```

### Build locally (no registry)
To build and inspect the image on your own machine without pushing, reuse the checkout above
(through `git rev-parse HEAD`), skip the `docker login`, and build with `--load` instead of
`--push`. `--load` puts the result in your local `docker images` store; it builds a single
platform (your host arch, or via qemu emulation), which is all we need here.
```
docker buildx build --no-cache \
  --platform "$PLATFORM" \
  -f scripts/Dockerfile.dev \
  -t inference-endpoint:$SHORT_SHA \
  --load \
  .
```
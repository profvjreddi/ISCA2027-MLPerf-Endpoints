# Llama3.1_8B Inference on GNR-AP

## LEGAL DISCLAIMER
To the extent that any data, datasets, or models are referenced by Intel or accessed using tools or code on this site such data, datasets and models are provided by the third party indicated as the source of such content. Intel does not create the data, datasets, or models, provide a license to any third-party data, datasets, or models referenced, and does not warrant their accuracy or quality. By accessing such data, dataset(s) or model(s) you agree to the terms associated with that content and that your use complies with the applicable license.

Intel expressly disclaims the accuracy, adequacy, or completeness of any data, datasets or models, and is not liable for any errors, omissions, or defects in such content, or for any reliance thereon. Intel also expressly disclaims any warranty of non-infringement with respect to such data, dataset(s), or model(s). Intel is not liable for any liability or damages relating to your use of such data, datasets, or models.

## Install endpoint client package
+ First install inference-endpoint app

```
# Clone the repository

git clone https://github.com/mlcommons/endpoints.git
pushd endpoints
ENDPOINTS_REPO_ROOT=${PWD}

# Create virtual environment
python3 -m venv endpoints-venv
source endpoints-venv/bin/activate

# As a user
pip install .
popd
```

## Set the Host OS Directories
Set the directories on the host system where model, dataset, and log files will reside. These locations will retain model and data content between Docker sessions.
```
export DATA_DIR="${DATA_DIR:-${PWD}/data}"
export MODEL_DIR="${MODEL_DIR:-${PWD}/model}"
export LOG_DIR="${LOG_DIR:-${PWD}/logs}"
```

## Download Model and Calibration Dataset [one-time operation]
To obtain the appropriate model, use the following instructions from MLCommons, and place them in the `${MODEL_DIR}`:

+ [GPT-OSS-120B](https://github.com/mlcommons/inference/tree/master/language/gpt-oss-120b#download-model-through-mlcflow-automation)


## Launch the Docker Image
In the Host OS environment, run the following after setting the proper Docker image name. If the Docker image is not on the system already, it will be retrieved from the registry.

```

export DOCKER_IMAGE=intel/mlperf:mlperf-inference-6.0-llama_xpu
export CUR_DIR=${PWD}
docker run --privileged -it -u root --rm \
        --ipc=host --net=host --cap-add=ALL \
        --device /dev/dri:/dev/dri \
        -v /dev/dri/by-path:/dev/dri/by-path \
        -e http_proxy=${http_proxy} \
        -e https_proxy=${https_proxy} \
        -e no_proxy=${no_proxy} \
        -v ${DATA_DIR}:/data \
        -v ${MODEL_DIR}:/model \
        -v ${LOG_DIR}:/logs \
        -v ${CUR_DIR}:/src \
        --workdir /workspace \
        --name mlperf-endpoints-gptoss-xpu \
        --entrypoint /bin/bash \
        ${DOCKER_IMAGE}
```

## Run Endpoint + Client

### Start endpoint (inside container)

```
export HOST=http://localhost
export PORT=8086

export VLLM_USE_V1=1
export ZE_AFFINITY_MASK=0,1,2,3
export VLLM_USE_TRITON_XPU_ATTN=1
export TENSOR_PARALLEL=4

export MAX_MODEL_LEN=131072
export MAX_NUM_SEQS=384
export MAX_NUM_BATCHED_TOKENS=2048

MODEL_NAME=<path/to/downloaded-reference-checkpoint> # "/model/gpt-oss-120b-mxfp4"
SERVED_MODEL_NAME=openai/gpt-oss-120b


NUM_GPUS=$(echo $ZE_AFFINITY_MASK | tr ',' '\n' | wc -l)
TP=1
DP=$(expr $NUM_GPUS / $TP)

vllm serve $MODEL_NAME \
  --served-model-name $SERVED_MODEL_NAME \
	--dtype bfloat16 \
	--port $PORT \
  --trust-remote-code \
	--no-enable-prefix-caching \
  --tensor-parallel $TENSOR_PARALLEL \
  --max-model-len $MAX_MODEL_LEN \
  --max-num-batched-tokens $MAX_NUM_BATCHED_TOKENS \
  --max_num_seqs $MAX_NUM_SEQS \
  --enforce-eager \
  --gpu_memory_utilization 0.87 \
  --disable-log-stats \
  --block-size 64 \
  --async_scheduling \
  --kv_cache_dtype fp8 2>&1 | tee /logs/vllm_gptoss_xpu_server.log &
```


### Warmup
+ This is run from the host (i.e detach from the container, back to your host terminal with `endpoints-env` activated)
+ We warmup the server with dummy dataset from endpoints repository

```

cp ${ENDPOINTS_REPO_ROOT}/tests/assets/datasets/dummy_1k.jsonl dummy_1k.jsonl

# Run warmup config
inference-endpoint benchmark from-config -c warmup-gptoss.yaml
```

### Run endpoint client

```
inference-endpoint benchmark from-config -c <path-to-concurrency-config>.yaml
```

Notes:
The results of each run will be reported and also saved in the `report_dir` value in the config yaml.
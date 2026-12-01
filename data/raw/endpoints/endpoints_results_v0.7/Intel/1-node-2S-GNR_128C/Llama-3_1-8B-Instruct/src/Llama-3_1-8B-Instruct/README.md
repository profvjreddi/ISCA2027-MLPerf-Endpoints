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
To obtain the appropriate model and calibration data, use the following instructions from MLCommons, and place them in the `${MODEL_DIR}` and `${DATA_DIR}` directory respectively:

+ [Llama3.1-8B model](https://github.com/mlcommons/inference/blob/master/language/llama3.1-8b/README.md#get-model) (BF16 checkpoint to use for quantization later)
+ [CNN_DailyMail_Calibration](https://github.com/mlcommons/inference/blob/master/language/llama3.1-8b/README.md#calibration)


## Launch the Docker Image
In the Host OS environment, run the following after setting the proper Docker image name. If the Docker image is not on the system already, it will be retrieved from the registry.

```

export DOCKER_IMAGE=vllm/vllm-openai-cpu:v0.23.0-x86_64
export CUR_DIR=${PWD}
docker run --privileged -it -u root --rm \
        --ipc=host --net=host --cap-add=ALL \
        -e http_proxy=${http_proxy} \
        -e https_proxy=${https_proxy} \
        -e no_proxy=${no_proxy} \
        -v ${DATA_DIR}:/data \
        -v ${MODEL_DIR}:/model \
        -v ${LOG_DIR}:/logs \
        -v ${CUR_DIR}:/src \
        --workdir /workspace \
        --name mlperf-endpoints-8b-gnr \
        --entrypoint /bin/bash \
        ${DOCKER_IMAGE}
```

## Calibrate the Model if not available [one-time operations]
Run this step inside the Docker container.  This operation will create and preserve a calibrated model along with the original model file.

```
pushd /src
pip install datasets==5.0.0 llmcompressor==0.12.0
python quantize_model.py --model-path /model/Llama-3.1-8B-Instruct --dataset-path /data/cnn_dailymail_calibration.json --quant-recipe quant_recipe.yaml
```

## Run Endpoint + Client

### Start endpoint (inside container)

```
export VLLM_CPU_KVCACHE_SPACE=200
export CPU_VISIBLE_MEMORY_NODES=0,1,2,3,4,5
export PORT=8080

export VLLM_CPU_NUM_OF_RESERVED_CPU=1
export MAX_NUM_SEQS=1536

MODEL_NAME=/model/Llama-3.1-8b-instruct-W8A8-FP8-KV
SERVED_MODEL_NAME=meta-llama/Llama-3.1-8B-Instruct
NUM_VISIBLE_MEMORY_NODES=$(echo $CPU_VISIBLE_MEMORY_NODES | tr ',' '\n' | wc -l)


export TP_SIZE=1 # NOTE: For concurrencies 128 or higher, use TP=1

export DP_SIZE=$(( NUM_VISIBLE_MEMORY_NODES / TP_SIZE ))
echo "NUM_VISIBLE_MEMORY_NODES: $NUM_VISIBLE_MEMORY_NODES"
vllm serve $MODEL_NAME \
  --served-model-name $SERVED_MODEL_NAME \
	--dtype bfloat16 \
	--port $PORT \
  --host 0.0.0.0 \
	--no-enable-prefix-caching \
  --max-num-seqs $MAX_NUM_SEQS \
	--max-model-len 16384 \
	--max-num-batched-tokens 32768 \
	--no-enforce-eager \
	--tensor-parallel-size ${TP_SIZE} \
	--data-parallel-size ${DP_SIZE} \
	--api-server-count $NUM_VISIBLE_MEMORY_NODES \
	--kv-cache-dtype fp8 \
	--trust-request-chat-template 2>&1 | tee /logs/vllm_8b_gnr_server.log &

```


### Warmup
+ This is run from the host (i.e detach from the container, back to your host terminal with `endpoints-env` activated)
+ We warmup the server with dummy dataset from endpoints repository

```
export HF_TOKEN=<your-hf-token> # Required to access "meta-llama/Llama-3.1-8B-Instruct" tokenizer by the client
cp ${ENDPOINTS_REPO_ROOT}/tests/assets/datasets/dummy_1k.jsonl dummy_1k.jsonl

# Run warmup config
inference-endpoint benchmark from-config -c warmup-8b.yaml
```

### Run endpoint client

```
inference-endpoint benchmark from-config -c <path-to-concurrency-config>.yaml
```

Notes:
The results of each run will be reported and also saved in the `report_dir` value in the config yaml.
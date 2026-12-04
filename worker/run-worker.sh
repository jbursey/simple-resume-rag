#!/bin/bash

podman image build -t local-container-worker -f ./Dockerfile .

podman container run --network local-llm-network local-container-worker
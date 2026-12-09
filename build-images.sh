#!/bin/bash

#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

# Terminate on error
set -e

# Prepare variables for later use
images=()
# The image will be pushed to GitHub Container Registry
repobase="${REPOBASE:-ghcr.io/generablack}"
# Configure the image name
reponame="betterrepo"
# Node.js 25+ no longer ships Corepack, install it from npm
# renovate: datasource=npm packageName=corepack
corepack_version=0.36.0

# Create a new empty container image and clean up staging artifacts on exit
container=$(buildah from scratch)
staged_imageroot=$(mktemp -d)
cleanup() {
    rm -rf "${staged_imageroot}"
    buildah rm "${container}" >/dev/null 2>&1 || true
}
trap cleanup EXIT

# Reuse existing nodebuilder-betterrepo container to speed up builds
if ! buildah containers --format "{{.ContainerName}}" | grep -q nodebuilder-betterrepo; then
    echo "Pulling NodeJS runtime..."
    buildah from --name nodebuilder-betterrepo -v "${PWD}:/usr/src:Z" docker.io/library/node:26.13.1-slim
    buildah run nodebuilder-betterrepo sh -c "npm install -g corepack@${corepack_version} && corepack enable"
fi

echo "Build static UI files with node..."
buildah run \
    --workingdir=/usr/src/ui \
    --env="NODE_OPTIONS=--openssl-legacy-provider" \
    nodebuilder-betterrepo \
    sh -c "yarn install --immutable && yarn build"

# Stage a clean imageroot copy without Python bytecode caches or working-tree chmod mutations
cp -a imageroot/. "${staged_imageroot}/"
find "${staged_imageroot}" -name '__pycache__' -type d -exec rm -rf {} +
find "${staged_imageroot}" -name '*.py[cod]' -type f -delete
find "${staged_imageroot}/actions" -mindepth 2 -maxdepth 2 -type f -name '[0-9]*' -exec chmod 0755 {} +
if [[ -d "${staged_imageroot}/bin" ]]; then
    find "${staged_imageroot}/bin" -maxdepth 1 -type f -exec chmod 0755 {} +
fi

# Add staged imageroot directory and built UI to the container image
buildah add "${container}" "${staged_imageroot}" /imageroot
buildah add "${container}" ui/dist /ui

# Configure rootless, zero-port, zero-container NS8 agent + UI module metadata
buildah config --entrypoint=/ \
    --label="org.nethserver.authorizations=" \
    --label="org.nethserver.tcp-ports-demand=0" \
    --label="org.nethserver.rootfull=0" \
    --label="org.nethserver.max-per-node=1" \
    --label="org.nethserver.min-core=3.0.0" \
    --label="org.nethserver.images=" \
    "${container}"

# Commit the image
buildah commit "${container}" "${repobase}/${reponame}"

# Append the image URL to the images array
images+=("${repobase}/${reponame}")

#
# Setup CI when pushing to GitHub.
# Warning! docker:// protocol expects lowercase letters (,,)
if [[ -n "${CI}" ]]; then
    # Set output value for GitHub Actions
    printf "images=%s\n" "${images[*],,}" >> "${GITHUB_OUTPUT}"
else
    # Just print info for manual push
    printf "Publish the images with:\n\n"
    for image in "${images[@],,}"; do printf "  buildah push %s docker://%s:%s\n" "${image}" "${image}" "${IMAGETAG:-latest}" ; done
    printf "\n"
fi

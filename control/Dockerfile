# cmexa-control: Docker CLI + compose plugin (official docker:cli image) and
# python3 + PyYAML for scripts/render_config.py. Built on the robot by
# deploy.sh (compose `pull_policy: build`), from the same checkout as the
# compose file it drives. Multi-arch (arm64 on the robots, amd64 for tests).
FROM docker:29-cli@sha256:cc8dfc3346c62e18fef4a763004e6a4a09edbe23c2796b5a531bc416fea27439

RUN apk add --no-cache python3 py3-yaml

COPY cmexa_control.py /usr/local/bin/cmexa_control.py

# The ENTRYPOINT of docker:cli (docker-entrypoint.sh) is not wanted here.
ENTRYPOINT ["python3", "-u", "/usr/local/bin/cmexa_control.py"]

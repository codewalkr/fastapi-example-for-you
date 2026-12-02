FROM registry.access.redhat.com/ubi9/python-312:latest

LABEL maintainer="Richard Walker"

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=UTF-8 \
    PIP_NO_CACHE_DIR=1

WORKDIR /opt/app-root/src

# Install the requirements first, so this layer is reused when only the code changes
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . ./

# OpenShift runs containers as a random user id in group 0 (root group),
# so give group 0 the same permissions as the owner
USER 0
RUN chgrp -R 0 /opt/app-root/src && chmod -R g=u /opt/app-root/src
USER 1001

EXPOSE 8080

CMD ["./start.sh"]

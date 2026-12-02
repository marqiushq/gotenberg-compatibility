# Marqius Kern's image with what advisories.py needs (Python 3 and poppler), the check run as the
# image's own user. IMAGE names the image to check, best by its digest.
ARG IMAGE=marqius/kern:0.12.20
FROM ${IMAGE}
USER root
RUN apk add --no-cache python3 poppler-utils
COPY advisories.py /check/advisories.py
USER gotenberg
ENTRYPOINT ["python3", "/check/advisories.py", "--bin", "/usr/bin/marqius-kern"]

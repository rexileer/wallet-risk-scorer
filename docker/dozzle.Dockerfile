# Alpine base has /bin/sh for our entrypoint
FROM alpine:3.19

RUN apk add --no-cache ca-certificates

# Copy dozzle binary from official image (which is FROM scratch, no shell)
COPY --from=amir20/dozzle:latest /dozzle /usr/local/bin/dozzle

COPY docker/dozzle-entrypoint.sh /entrypoint.sh
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh

EXPOSE 8080

ENTRYPOINT ["/entrypoint.sh"]

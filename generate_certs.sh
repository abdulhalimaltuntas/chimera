#!/bin/bash
set -e


EXTRA_SAN=""
CLIENT_CN="agent-001"
FORCE_SERVER=false

while [[ $
    case "$1" in
        --san)
            EXTRA_SAN="$2"
            shift 2
            ;;
        --force-server)
            FORCE_SERVER=true
            shift
            ;;
        *)
            CLIENT_CN="$1"
            shift
            ;;
    esac
done

mkdir -p certs


if [[ ! -f "certs/ca.crt" ]]; then
    echo "Generating CA..."
    openssl req -x509 -newkey rsa:4096 -keyout certs/ca.key -out certs/ca.crt -days 365 -nodes -subj "/CN=Chimera CA" \
        -addext "basicConstraints=critical,CA:TRUE" \
        -addext "keyUsage=critical,keyCertSign,cRLSign"
else
    echo "CA exists. Skipping..."
fi



SAN="DNS:localhost,IP:127.0.0.1,IP:0.0.0.0"
if [[ -n "$EXTRA_SAN" ]]; then
    SAN="${SAN},${EXTRA_SAN}"
fi

if [[ ! -f "certs/server.crt" ]] || [[ "$FORCE_SERVER" == true ]]; then
    if [[ "$FORCE_SERVER" == true ]]; then
        echo "Force-regenerating Server Cert with SAN: $SAN"
        rm -f certs/server.crt certs/server.key certs/server.csr
    else
        echo "Generating Server Cert with SAN: $SAN"
    fi
    openssl req -newkey rsa:4096 -keyout certs/server.key -out certs/server.csr -nodes -subj "/CN=chimera-server" \
        -addext "subjectAltName = ${SAN}"
    openssl x509 -req -in certs/server.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial -out certs/server.crt -days 365 \
        -copy_extensions copy
else
    echo "Server Cert exists. Skipping... (use --force-server to regenerate)"
fi


echo "Generating client certificate for CN=$CLIENT_CN"
openssl req -newkey rsa:4096 -keyout certs/client.key -out certs/client.csr -nodes -subj "/CN=$CLIENT_CN"
openssl x509 -req -in certs/client.csr -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial -out certs/client.crt -days 365

echo "Certs generated in certs/"

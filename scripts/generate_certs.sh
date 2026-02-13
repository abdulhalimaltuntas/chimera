#!/bin/bash
set -e

# Directory for certs
CERT_DIR="certs"
mkdir -p "$CERT_DIR"
cd "$CERT_DIR"

echo "[*] Generating CA..."
openssl genrsa -out ca.key 4096
openssl req -new -x509 -days 365 -key ca.key -out ca.crt -subj "/C=TR/ST=Istanbul/L=Istanbul/O=Chimera/OU=Security/CN=ChimeraCA"

echo "[*] Generating Server Certs..."
openssl genrsa -out server.key 4096
openssl req -new -key server.key -out server.csr -subj "/C=TR/ST=Istanbul/L=Istanbul/O=Chimera/OU=Server/CN=localhost"
openssl x509 -req -days 365 -in server.csr -CA ca.crt -CAkey ca.key -set_serial 01 -out server.crt

echo "[*] Generating Client Certs..."
openssl genrsa -out client.key 4096
openssl req -new -key client.key -out client.csr -subj "/C=TR/ST=Istanbul/L=Istanbul/O=Chimera/OU=Agent/CN=agent"
openssl x509 -req -days 365 -in client.csr -CA ca.crt -CAkey ca.key -set_serial 02 -out client.crt

rm *.csr
echo "[+] Certificates generated in $CERT_DIR"

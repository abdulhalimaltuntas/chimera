// Package crypto provides AES-256-GCM encryption/decryption.
//
// Wire format (interoperable with the Python server):
//
//	nonce (12 bytes) || ciphertext || tag (16 bytes)
//
// The Go crypto/cipher AEAD interface appends the tag to ciphertext
// automatically, matching the Python cryptography library behaviour.
package crypto

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"errors"
	"io"
)

const (
	KeySize   = 32 // AES-256
	NonceSize = 12 // recommended for GCM
	TagSize   = 16
)

// GenerateKey returns a cryptographically secure 256-bit key.
func GenerateKey() ([]byte, error) {
	key := make([]byte, KeySize)
	if _, err := io.ReadFull(rand.Reader, key); err != nil {
		return nil, err
	}
	return key, nil
}

// Encrypt encrypts plaintext with AES-256-GCM.
// Returns nonce(12) || ciphertext || tag(16).
func Encrypt(plaintext, key []byte) ([]byte, error) {
	if len(key) != KeySize {
		return nil, errors.New("crypto: key must be 32 bytes")
	}

	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}

	gcm, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}

	nonce := make([]byte, NonceSize)
	if _, err := io.ReadFull(rand.Reader, nonce); err != nil {
		return nil, err
	}

	// Seal appends ciphertext+tag to the nonce prefix
	sealed := gcm.Seal(nonce, nonce, plaintext, nil)
	return sealed, nil
}

// Decrypt decrypts a blob produced by Encrypt.
func Decrypt(blob, key []byte) ([]byte, error) {
	if len(key) != KeySize {
		return nil, errors.New("crypto: key must be 32 bytes")
	}
	if len(blob) < NonceSize+TagSize {
		return nil, errors.New("crypto: ciphertext too short")
	}

	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}

	gcm, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}

	nonce := blob[:NonceSize]
	ciphertext := blob[NonceSize:]

	return gcm.Open(nil, nonce, ciphertext, nil)
}

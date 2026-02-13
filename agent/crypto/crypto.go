package crypto

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"errors"
	"io"
)

const (
	KeySize   = 32
	NonceSize = 12
	TagSize   = 16
	HMACSize  = 32
)

func GenerateKey() ([]byte, error) {
	key := make([]byte, KeySize)
	if _, err := io.ReadFull(rand.Reader, key); err != nil {
		return nil, err
	}
	return key, nil
}

func computeHMAC(data, key []byte) []byte {
	h := hmac.New(sha256.New, key)
	h.Write(data)
	return h.Sum(nil)
}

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

	sealed := gcm.Seal(nonce, nonce, plaintext, nil)

	mac := computeHMAC(sealed, key)
	return append(sealed, mac...), nil
}

func Decrypt(blob, key []byte, fallbackKeys ...[]byte) ([]byte, error) {
	minSize := NonceSize + TagSize + HMACSize
	if len(blob) < minSize {
		return nil, errors.New("crypto: ciphertext too short")
	}

	keysToTry := append([][]byte{key}, fallbackKeys...)

	for _, k := range keysToTry {
		if len(k) != KeySize {
			continue
		}

		macStart := len(blob) - HMACSize
		data := blob[:macStart]
		expectedMAC := blob[macStart:]
		actualMAC := computeHMAC(data, k)

		if !hmac.Equal(expectedMAC, actualMAC) {
			continue
		}

		block, err := aes.NewCipher(k)
		if err != nil {
			continue
		}

		gcm, err := cipher.NewGCM(block)
		if err != nil {
			continue
		}

		nonce := data[:NonceSize]
		ciphertext := data[NonceSize:]

		plaintext, err := gcm.Open(nil, nonce, ciphertext, nil)
		if err == nil {
			return plaintext, nil
		}
	}

	return nil, errors.New("crypto: decryption failed (HMAC or GCM error)")
}

package domain

import (
	"errors"
	"net/http"
	"time"
)

const MaxImageBytes = 10 * 1024 * 1024

var ErrInvalidImage = errors.New("choose a JPEG, PNG, GIF or WebP image of 10 MB or less")
var ErrImageNotFound = errors.New("image not found")

type StoredImage struct {
	ID               string    `bson:"_id" json:"id"`
	OriginalFilename string    `bson:"original_filename" json:"original_filename"`
	MIMEType         string    `bson:"mime_type" json:"mime_type"`
	StoragePath      string    `bson:"storage_path" json:"-"`
	CreatedAt        time.Time `bson:"created_at" json:"created_at"`
}

// Trust the bytes, not the filename or client-supplied Content-Type. SVG is intentionally excluded.
func ValidateImage(data []byte) (string, error) {
	if len(data) == 0 || len(data) > MaxImageBytes {
		return "", ErrInvalidImage
	}
	mimeType := http.DetectContentType(data)
	switch mimeType {
	case "image/jpeg", "image/png", "image/gif", "image/webp":
		return mimeType, nil
	default:
		return "", ErrInvalidImage
	}
}

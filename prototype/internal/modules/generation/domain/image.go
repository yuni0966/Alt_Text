package domain

import imagedomain "Backend/internal/modules/image/domain"

type StoredImage = imagedomain.StoredImage

const MaxImageBytes = imagedomain.MaxImageBytes

var ErrInvalidImage = imagedomain.ErrInvalidImage
var ErrImageNotFound = imagedomain.ErrImageNotFound

func ValidateImage(data []byte) (string, error) { return imagedomain.ValidateImage(data) }

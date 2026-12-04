package domain

import "testing"

func TestValidateImage(t *testing.T) {
	for _, data := range [][]byte{nil, []byte("<svg xmlns='http://www.w3.org/2000/svg'></svg>"), []byte("not an image.jpg"), make([]byte, MaxImageBytes+1)} {
		if _, err := ValidateImage(data); err == nil {
			t.Fatal("invalid or oversized image accepted")
		}
	}
	if mime, err := ValidateImage([]byte("GIF89a")); err != nil || mime != "image/gif" {
		t.Fatal("GIF signature not recognised", mime, err)
	}
}

package domain

// GenerateRequest contains provider-independent input required to generate
// accessible Alt Text.
type GenerateRequest struct {
	History       []HistoryMessage
	ActiveImageID string
	// Application-owned output preferences, not raw user instructions.
	OutputGuidance   string
	OriginalFilename string
	ImageData        []byte
	ImageMIMEType    string
	Context          string
	UserRequest      string
}

// GenerateResult is the raw result returned by a VisionModel implementation.
type GenerateResult struct {
	AltText  string `json:"alt_text"`
	Provider string `json:"provider,omitempty"`
	Model    string `json:"model,omitempty"`
}

// HistoryMessage preserves roles; only the selected active image has attached pixels.
type HistoryMessage struct{ Role, Text, ImageID string }

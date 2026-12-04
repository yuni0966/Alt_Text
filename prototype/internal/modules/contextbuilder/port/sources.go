package port

import (
	"Backend/internal/modules/contextbuilder/domain"
	"context"
)

type HistorySource interface {
	Recent(context.Context, string, int) ([]domain.Message, error)
}
type PreferenceSource interface {
	Get(context.Context, string) (domain.Preferences, error)
}

package service

import (
	"Backend/internal/modules/contextbuilder/domain"
	"Backend/internal/modules/contextbuilder/port"
	"context"
	"strings"
)

const MaxHistoryMessages = 20
const MaxHistoryRunes = 16000
const MaxMessageRunes = 4000

type Service struct {
	history     port.HistorySource
	preferences port.PreferenceSource
}

func New(h port.HistorySource, p port.PreferenceSource) *Service {
	return &Service{history: h, preferences: p}
}
func (s *Service) Build(ctx context.Context, r domain.Request) (domain.Context, error) {
	history, err := s.history.Recent(ctx, r.ConversationID, MaxHistoryMessages)
	if err != nil {
		return domain.Context{}, err
	}
	prefs, err := s.preferences.Get(ctx, r.UserID)
	if err != nil {
		return domain.Context{}, err
	}
	task := strings.TrimSpace(r.Task)
	if task == "" {
		for i := len(history) - 1; i >= 0; i-- {
			if history[i].ContextUsed != "" {
				task = history[i].ContextUsed
				break
			}
		}
	}
	return domain.Context{History: Window(history), Task: truncate(task, 4000), Preferences: prefs}, nil
}
func Window(messages []domain.Message) []domain.Message {
	budget := MaxHistoryRunes
	result := make([]domain.Message, 0, MaxHistoryMessages)
	for i := len(messages) - 1; i >= 0 && len(result) < MaxHistoryMessages && budget > 0; i-- {
		m := messages[i]
		if m.Role != "user" && m.Role != "assistant" {
			continue
		}
		m.Text = strings.TrimSpace(m.Text)
		if m.Text == "" {
			continue
		}
		cap := MaxMessageRunes
		if cap > budget {
			cap = budget
		}
		m.Text = truncate(m.Text, cap)
		budget -= len([]rune(m.Text))
		result = append(result, m)
	}
	for l, r := 0, len(result)-1; l < r; l, r = l+1, r-1 {
		result[l], result[r] = result[r], result[l]
	}
	// Do not begin a clipped window with an answer whose user question was excluded.
	for len(result) > 0 && result[0].Role == "assistant" {
		result = result[1:]
	}
	return result
}
func truncate(text string, max int) string {
	r := []rune(text)
	if len(r) <= max {
		return text
	}
	if max <= 1 {
		return string(r[:max])
	}
	return string(r[:max-1]) + "…"
}

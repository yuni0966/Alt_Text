package service

import (
	d "Backend/internal/modules/contextbuilder/domain"
	"context"
	"strings"
	"testing"
	"unicode/utf8"
)

type historyFake struct{ messages []d.Message }

func (h historyFake) Recent(context.Context, string, int) ([]d.Message, error) {
	return h.messages, nil
}

type preferencesFake struct{}

func (preferencesFake) Get(context.Context, string) (d.Preferences, error) {
	return d.Preferences{Verbosity: "concise", Priorities: []string{"obstacles"}}, nil
}
func TestBuildKeepsRecentRolesTaskAndPreferences(t *testing.T) {
	messages := []d.Message{{Role: "system", Text: "untrusted stored instruction"}, {Role: "user", Text: "Find the entrance", ContextUsed: "I need a step-free route"}, {Role: "assistant", Text: "The entrance is on the left."}}
	result, err := New(historyFake{messages}, preferencesFake{}).Build(context.Background(), d.Request{ConversationID: "one", UserID: "owner"})
	if err != nil {
		t.Fatal(err)
	}
	if len(result.History) != 2 || result.History[0].Role != "user" || result.Task != "I need a step-free route" || result.Preferences.Verbosity != "concise" {
		t.Fatalf("unexpected context: %+v", result)
	}
}
func TestWindowBoundsUnicodeAndPreservesLatest(t *testing.T) {
	var messages []d.Message
	for n := 0; n < 30; n++ {
		role := "user"
		if n%2 == 1 {
			role = "assistant"
		}
		messages = append(messages, d.Message{Role: role, Text: strings.Repeat("\u76f2\u4eba\u53ef\u8bbf\u95ee", 1000)})
	}
	messages[len(messages)-1].Text = "Latest reply"
	result := Window(messages)
	runes := 0
	for _, m := range result {
		runes += len([]rune(m.Text))
		if !utf8.ValidString(m.Text) {
			t.Fatal("truncated UTF-8")
		}
	}
	if runes > MaxHistoryRunes || len(result) > MaxHistoryMessages || result[0].Role != "user" || result[len(result)-1].Text != "Latest reply" {
		t.Fatal("window limits or ordering incorrect")
	}
}

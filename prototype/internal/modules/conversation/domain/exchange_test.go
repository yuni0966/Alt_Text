package domain

import (
	"errors"
	"reflect"
	"testing"
)

func TestResolveExchangeLegacyAndModern(t *testing.T) {
	items := []ExchangeMessage{
		{ID: "u1", Role: MessageRoleUser, ImageID: "shared"},
		{ID: "a1", Role: MessageRoleAssistant},
		{ID: "a1b", Role: MessageRoleAssistant},
		{ID: "u2", Role: MessageRoleUser},
		{ID: "a2", Role: MessageRoleAssistant},
		{ID: "u3", Role: MessageRoleUser, TurnID: "modern", ImageID: "new"},
		{ID: "a3", Role: MessageRoleAssistant, TurnID: "modern"},
		{ID: "u4", Role: MessageRoleUser, TurnID: "next"},
		{ID: "a4", Role: MessageRoleAssistant, TurnID: "next"},
	}
	for _, tc := range []struct {
		anchor     string
		ids, turns []string
	}{
		{"u1", []string{"u1", "a1", "a1b"}, []string{}},
		{"a1b", []string{"u1", "a1", "a1b"}, []string{}},
		{"a2", []string{"u2", "a2"}, []string{}},
		{"a3", []string{"u3", "a3"}, []string{"modern"}},
	} {
		t.Run(tc.anchor, func(t *testing.T) {
			got, err := ResolveExchange("c", tc.anchor, items)
			if err != nil || !reflect.DeepEqual(got.MessageIDs, tc.ids) || !reflect.DeepEqual(got.TurnIDs, tc.turns) {
				t.Fatalf("got=%+v err=%v", got, err)
			}
		})
	}
}

func TestResolveExchangeNeverCrossesBoundariesAndRetriesDeletedAnchor(t *testing.T) {
	items := []ExchangeMessage{
		{ID: "old-u", Role: MessageRoleUser, DeletedExchangeID: "old-u", ImageID: "old-image"},
		{ID: "old-a", Role: MessageRoleAssistant, DeletedExchangeID: "old-u"},
		{ID: "orphan", Role: MessageRoleAssistant},
		{ID: "u", Role: MessageRoleUser},
		{ID: "system", Role: MessageRoleSystem},
		{ID: "orphan2", Role: MessageRoleAssistant},
		{ID: "new-u", Role: MessageRoleUser, TurnID: "new"},
		{ID: "new-a", Role: MessageRoleAssistant, TurnID: "new"},
		{ID: "orphan3", Role: MessageRoleAssistant},
	}
	for _, anchor := range []string{"orphan", "orphan2", "orphan3", "u"} {
		got, err := ResolveExchange("c", anchor, items)
		if err != nil || !reflect.DeepEqual(got.MessageIDs, []string{anchor}) {
			t.Fatalf("%s crossed boundary: %+v %v", anchor, got, err)
		}
	}
	got, err := ResolveExchange("c", "old-a", items)
	if err != nil || !reflect.DeepEqual(got.MessageIDs, []string{"old-u", "old-a"}) || !reflect.DeepEqual(got.ImageIDs, []string{"old-image"}) {
		t.Fatalf("lost retry metadata: %+v %v", got, err)
	}
	for _, id := range []string{"missing", "system"} {
		if _, err := ResolveExchange("c", id, items); !errors.Is(err, ErrMessageNotFound) {
			t.Fatal(err)
		}
	}
}

import itertools
from datetime import datetime

import streamlit as st


WEEKDAY_NAMES = (
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Vendredi",
    "Samedi",
    "Dimanche",
)
DAYS_IN_RECENT_PERIOD = 7


class HistoryPage:
    def __init__(self, conversation_store, chat_session):
        self.conversation_store = conversation_store
        self.chat_session = chat_session
        st.session_state.setdefault("renaming_conversation_id", None)

    @staticmethod
    def count_days_ago(updated_at, now):
        return max(0, (now.date() - updated_at.date()).days)

    @classmethod
    def get_group_label(cls, updated_at, now):
        days_ago = cls.count_days_ago(updated_at, now)
        if days_ago == 0:
            return "Aujourd'hui"
        if days_ago == 1:
            return "Hier"
        if days_ago < DAYS_IN_RECENT_PERIOD:
            return "Cette semaine"

        return "Plus ancien"

    @classmethod
    def format_date(cls, updated_at, now):
        days_ago = cls.count_days_ago(updated_at, now)
        if days_ago < 2:
            return updated_at.strftime("%H:%M")
        if days_ago < DAYS_IN_RECENT_PERIOD:
            return WEEKDAY_NAMES[updated_at.weekday()]

        return updated_at.strftime("%d/%m/%Y")

    def render(self):
        self.display_header()
        self.display_new_conversation_button()
        self.display_conversations()

    def display_header(self):
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button(
                "Retour", icon=":material/arrow_back:", key="history_back_button"
            ):
                self.chat_session.close_history()
                st.rerun()
            st.subheader("Conversations")

    def display_new_conversation_button(self):
        if st.button(
            "Nouvelle conversation",
            icon=":material/add:",
            type="primary",
            key="new_conversation_button",
            use_container_width=True,
        ):
            self.chat_session.start_new_conversation()
            st.rerun()

    def display_conversations(self):
        conversations = self.conversation_store.list_conversations()
        if not conversations:
            st.caption("Aucune conversation pour le moment.")
            return

        now = datetime.now()
        for group_label, group_conversations in itertools.groupby(
            conversations,
            key=lambda conversation: self.get_group_label(
                conversation.updated_at, now
            ),
        ):
            st.markdown(f"**{group_label}**")
            for conversation in group_conversations:
                self.display_conversation(conversation, now)

    def display_conversation(self, conversation, now):
        if st.session_state.renaming_conversation_id == conversation.conversation_id:
            self.display_rename_form(conversation)
            return

        conversation_id = conversation.conversation_id
        with st.container(key=f"conversation_row_{conversation_id}"):
            title_column, rename_column, delete_column = st.columns(
                [6, 1, 1], vertical_alignment="center"
            )
            if title_column.button(
                conversation.title,
                key=f"open_conversation_{conversation_id}",
                use_container_width=True,
            ):
                self.chat_session.open_conversation(conversation_id)
                st.rerun()
            title_column.caption(self.format_date(conversation.updated_at, now))

            if rename_column.button(
                " ",
                icon=":material/edit:",
                key=f"rename_conversation_{conversation_id}",
                help="Renommer",
            ):
                st.session_state.renaming_conversation_id = conversation_id
                st.rerun()

            if delete_column.button(
                " ",
                icon=":material/delete:",
                key=f"delete_conversation_{conversation_id}",
                help="Supprimer",
            ):
                self.confirm_deletion(conversation_id)

    def display_rename_form(self, conversation):
        conversation_id = conversation.conversation_id
        new_title = st.text_input(
            "Titre de la conversation",
            value=conversation.title,
            key=f"rename_input_{conversation_id}",
            label_visibility="collapsed",
        ).strip()

        confirm_column, cancel_column = st.columns(2)
        if confirm_column.button(
            "Valider",
            icon=":material/check:",
            key=f"confirm_rename_{conversation_id}",
            use_container_width=True,
        ):
            if new_title:
                self.conversation_store.rename_conversation(
                    conversation_id, new_title
                )
            st.session_state.renaming_conversation_id = None
            st.rerun()

        if cancel_column.button(
            "Annuler",
            icon=":material/close:",
            key=f"cancel_rename_{conversation_id}",
            use_container_width=True,
        ):
            st.session_state.renaming_conversation_id = None
            st.rerun()

    def confirm_deletion(self, conversation_id):
        @st.dialog("Supprimer cette conversation ?")
        def deletion_dialog():
            st.caption("Les messages et les images seront supprimés définitivement.")
            cancel_column, delete_column = st.columns(2)

            if cancel_column.button(
                "Annuler", key="cancel_deletion_button", use_container_width=True
            ):
                st.rerun()

            if delete_column.button(
                "Supprimer",
                type="primary",
                key="confirm_deletion_button",
                use_container_width=True,
            ):
                self.conversation_store.delete_conversation(conversation_id)
                self.chat_session.forget_conversation(conversation_id)
                st.rerun()

        deletion_dialog()

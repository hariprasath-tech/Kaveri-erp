"""
URL routing for Kaveri Foods ERP Voice Assistant API.
"""

from django.urls import path

from apps.api.assistant import views

app_name = "assistant"

urlpatterns = [
    path("chat/", views.assistant_chat_view, name="chat"),
    path("lexicon/", views.assistant_lexicon_view, name="lexicon"),
]

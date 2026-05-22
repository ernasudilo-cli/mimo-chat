"""Tests for MiMo Chat backend."""

import pytest
import uuid
from backend.database import init_db, Conversation, Message, UsageLog
from backend.client import MiMoClient, REASONING_MODES


class TestDatabase:
    """Test database models and operations."""

    def setup_method(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        self.engine = create_engine("sqlite:///:memory:")
        from backend.database import Base
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def test_create_conversation(self):
        db = self.Session()
        convo = Conversation(id=str(uuid.uuid4()), title="Test Chat")
        db.add(convo)
        db.commit()
        assert db.query(Conversation).count() == 1
        db.close()

    def test_create_message(self):
        db = self.Session()
        convo_id = str(uuid.uuid4())
        db.add(Conversation(id=convo_id, title="Test"))
        db.add(Message(conversation_id=convo_id, role="user", content="Hello"))
        db.add(Message(conversation_id=convo_id, role="assistant", content="Hi!", reasoning_content="thinking..."))
        db.commit()
        assert db.query(Message).count() == 2
        db.close()

    def test_cascade_delete(self):
        db = self.Session()
        convo_id = str(uuid.uuid4())
        db.add(Conversation(id=convo_id, title="Test"))
        db.add(Message(conversation_id=convo_id, role="user", content="Hello"))
        db.commit()
        convo = db.query(Conversation).filter(Conversation.id == convo_id).first()
        db.delete(convo)
        db.commit()
        assert db.query(Message).count() == 0
        db.close()

    def test_usage_log(self):
        db = self.Session()
        db.add(UsageLog(
            conversation_id="test-id",
            model="mimo-v2.5-pro",
            tokens_in=100,
            tokens_out=200,
            reasoning_tokens=50,
            elapsed_ms=1500,
        ))
        db.commit()
        assert db.query(UsageLog).count() == 1
        db.close()


class TestClient:
    """Test MiMo client."""

    def test_client_init(self):
        client = MiMoClient("https://api.test.com/v1", "test-key", "mimo-v2.5-pro")
        assert client.api_base == "https://api.test.com/v1"
        assert client.api_key == "test-key"
        assert client.model == "mimo-v2.5-pro"

    def test_build_messages_basic(self):
        client = MiMoClient("https://api.test.com/v1", "key")
        messages = client.build_messages("Hello", [], "", "default")
        assert len(messages) == 1
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Hello"

    def test_build_messages_with_system(self):
        client = MiMoClient("https://api.test.com/v1", "key")
        messages = client.build_messages("Hello", [], "You are helpful", "default")
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are helpful"

    def test_build_messages_with_history(self):
        client = MiMoClient("https://api.test.com/v1", "key")
        history = [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello!"},
        ]
        messages = client.build_messages("How are you?", history, "", "default")
        assert len(messages) == 3
        assert messages[2]["role"] == "user"
        assert messages[2]["content"] == "How are you?"

    def test_build_messages_with_reasoning_mode(self):
        client = MiMoClient("https://api.test.com/v1", "key")
        messages = client.build_messages("Explain gravity", [], "", "socratic")
        assert len(messages) == 2
        assert "Socratic" in messages[0]["content"]

    def test_reasoning_modes_exist(self):
        assert "default" in REASONING_MODES
        assert "step-by-step" in REASONING_MODES
        assert "socratic" in REASONING_MODES
        assert "adversarial" in REASONING_MODES
        assert "eli5" in REASONING_MODES
        assert "academic" in REASONING_MODES
        assert "creative" in REASONING_MODES
        assert "concise" in REASONING_MODES


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

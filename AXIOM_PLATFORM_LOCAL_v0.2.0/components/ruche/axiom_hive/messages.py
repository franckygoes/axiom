from __future__ import annotations

import copy
import hashlib
import hmac
from typing import Any, Dict, List

from .common import canonical_bytes, digest
from .errors import HiveError
from .registry import BlueprintRegistry


GENESIS_HASH = "sha256:" + "0" * 64


class DirectMessageLedger:
    def __init__(self, hive_id: str, run_id: str, registry: BlueprintRegistry, routes: Dict[str, List[str]], clock) -> None:
        self.hive_id = hive_id
        self.run_id = run_id
        self.registry = registry
        self.routes = {sender: tuple(recipients) for sender, recipients in routes.items()}
        self.clock = clock
        self._messages: List[Dict[str, Any]] = []

    def issue(self, sender: str, recipient: str, message_type: str, payload: Any) -> Dict[str, Any]:
        if recipient not in self.routes.get(sender, ()):
            raise HiveError("ROUTE_NOT_AUTHORIZED", "Direct route is not authorized", "%s->%s" % (sender, recipient))
        if sender != "HIVE_SYSTEM":
            blueprint = self.registry.blueprint(sender)
            if recipient != blueprint["allowed_recipient"] or message_type not in blueprint["emits"]:
                raise HiveError("BLUEPRINT_ROUTE_VIOLATION", "Sender Blueprint forbids the message", sender)
            sender_digest = self.registry.blueprint_digest(sender)
        else:
            sender_digest = "SYSTEM_AUTHORITY"
        if recipient != "HIVE_SYSTEM":
            target = self.registry.blueprint(recipient)
            if message_type not in target["accepts"]:
                raise HiveError("RECIPIENT_CONTRACT_VIOLATION", "Recipient does not accept message type", recipient)
        sequence = len(self._messages)
        body = {
            "schema_version": "0.1",
            "hive_id": self.hive_id,
            "run_id": self.run_id,
            "message_id": "MSG-%04d" % sequence,
            "sequence": sequence,
            "timestamp_utc": self.clock(),
            "sender": sender,
            "recipient": recipient,
            "message_type": message_type,
            "payload": copy.deepcopy(payload),
            "sender_blueprint_digest": sender_digest,
            "previous_message_hash": self._messages[-1]["message_hash"] if self._messages else GENESIS_HASH,
        }
        message_hash = digest(body)
        auth_tag = hmac.new(self.registry.key(sender), canonical_bytes(body), hashlib.sha256).hexdigest()
        message = dict(body, message_hash=message_hash, auth_tag="hmac-sha256:" + auth_tag)
        self.verify(message)
        self._messages.append(message)
        return copy.deepcopy(message)

    def verify(self, message: Dict[str, Any]) -> bool:
        try:
            body = {key: value for key, value in message.items() if key not in {"message_hash", "auth_tag"}}
            expected_hash = digest(body)
            expected_tag = "hmac-sha256:" + hmac.new(
                self.registry.key(message["sender"]), canonical_bytes(body), hashlib.sha256
            ).hexdigest()
            if not hmac.compare_digest(message["message_hash"], expected_hash):
                raise HiveError("MESSAGE_HASH_INVALID", "Message integrity check failed", message.get("message_id", ""))
            if not hmac.compare_digest(message["auth_tag"], expected_tag):
                raise HiveError("MESSAGE_AUTH_INVALID", "Message authentication failed", message.get("message_id", ""))
            return True
        except (KeyError, TypeError, ValueError) as error:
            if isinstance(error, HiveError):
                raise
            raise HiveError("MESSAGE_CONTRACT_ERROR", str(error))

    def messages(self):
        return copy.deepcopy(self._messages)

    def verify_chain(self) -> bool:
        previous = GENESIS_HASH
        try:
            for index, message in enumerate(self._messages):
                if message["sequence"] != index or message["previous_message_hash"] != previous:
                    return False
                self.verify(message)
                previous = message["message_hash"]
            return True
        except HiveError:
            return False

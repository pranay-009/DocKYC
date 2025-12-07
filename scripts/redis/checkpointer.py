import json
import redis.asyncio as redis
from langgraph.checkpoint.base import BaseCheckpointSaver, CheckpointTuple


class RedisCheckpointer(BaseCheckpointSaver):
    def __init__(self, redis_url="redis://localhost:6379/0", ttl_seconds=86400):
        self.redis = redis.from_url(redis_url)
        self.ttl = ttl_seconds

    def _key(self, config):
        """LangGraph gives a checkpoint_config dict. We must turn it into a redis key."""
        # session_id is what YOU pass in config={"configurable": {"session_id": ...}}
        session_id = config["configurable"].get("session_id")
        if not session_id:
            raise ValueError("session_id missing in checkpoint_config")
        return f"checkpoint:{session_id}"

    async def aget_tuple(self, checkpoint_config) -> CheckpointTuple | None:
        key = self._key(checkpoint_config)
        raw = await self.redis.get(key)
        if not raw:
            return None

        data = json.loads(raw)

        return CheckpointTuple(
            config=checkpoint_config,
            checkpoint=data["checkpoint"],
            metadata=data.get("metadata", {}),
        )

    async def aput_tuple(self, checkpoint_config, checkpoint: dict, metadata: dict):
        key = self._key(checkpoint_config)

        payload = json.dumps({
            "checkpoint": checkpoint,
            "metadata": metadata or {}
        })

        await self.redis.set(key, payload, ex=self.ttl)

    async def acreate_checkpoint(self, checkpoint_config, checkpoint, metadata):
        """LangGraph calls this during node execution."""
        await self.aput_tuple(checkpoint_config, checkpoint, metadata)
        return checkpoint

    async def asave(self, checkpoint_config, checkpoint, metadata):
        await self.aput_tuple(checkpoint_config, checkpoint, metadata)

    async def aload(self, checkpoint_config):
        tup = await self.aget_tuple(checkpoint_config)
        if tup:
            return tup.checkpoint
        return None

    async def acommit(self, checkpoint_config):
        """No-op for Redis—but required."""
        return

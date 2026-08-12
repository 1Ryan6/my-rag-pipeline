from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.chat_store import (
    add_message,
    create_chat,
    delete_chat,
    get_messages,
    list_chats,
    rename_chat,
)

router = APIRouter(prefix="/chats", tags=["chats"])


class CreateChatRequest(BaseModel):
    title: str = "New Chat"


class RenameRequest(BaseModel):
    title: str


class AddMessageRequest(BaseModel):
    role: str
    content: str


@router.get("", response_model=list[dict])
async def get_all_chats():
    """Returns all chat sessions ordered by most recent first."""
    return list_chats()


@router.post("", status_code=201)
async def new_chat(request: CreateChatRequest):
    """Creates a new chat session and returns it."""
    return create_chat(request.title)


@router.delete("/{chat_id}", status_code=200)
async def remove_chat(chat_id: str):
    """Deletes a chat session and all its messages."""
    if not delete_chat(chat_id):
        raise HTTPException(status_code=404, detail="Chat not found.")
    return {"message": "Chat deleted."}


@router.patch("/{chat_id}/rename", status_code=200)
async def patch_rename(chat_id: str, request: RenameRequest):
    """Renames a chat session."""
    if not rename_chat(chat_id, request.title):
        raise HTTPException(status_code=404, detail="Chat not found.")
    return {"message": "Chat renamed."}


@router.get("/{chat_id}/messages", response_model=list[dict])
async def get_chat_messages(chat_id: str):
    """Returns all messages in a chat session ordered chronologically."""
    return get_messages(chat_id)


@router.post("/{chat_id}/messages", status_code=201)
async def post_message(chat_id: str, request: AddMessageRequest):
    """Appends a message to a chat session."""
    return add_message(chat_id, request.role, request.content)

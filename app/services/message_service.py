from sqlalchemy.ext.asyncio import AsyncSession

from app.core.extensions import BusinessRuleViolation, EntityNotFound, PermissionDenied
from app.models.message import Message
from app.repositories.message_repository import MessageRepository
from app.schemas.message import MessageCreate
from app.services.document_service import DocumentService
from app.services.user_service import UserService


class MessageService:
    def __init__(self, db: AsyncSession):
        self.doc_service = DocumentService(db)
        self.user_service = UserService(db)
        self.msg_repo = MessageRepository(db)

    async def send_message(self, msg_in: MessageCreate, sender_id: int):
        # Verify Document Ownership and Status
        doc = await self.doc_service.get_document_by_id(msg_in.document_id)
        if not doc:
            raise EntityNotFound("Document")
        
        if doc.owner_id != sender_id:
            raise PermissionDenied("You do not own this document")
        
        # Enforce "Send Only Signed" Rule
        if doc.status != "signed":
            raise BusinessRuleViolation("You can only send signed documents")
        
        # Verify Receiver Exists
        receiver = await self.user_service.get_user_by_id(msg_in.receiver_id)
        if not receiver:
            raise EntityNotFound("Receiver user")
        
        # Create Message
        db_msg = Message(
            sender_id=sender_id,
            receiver_id=msg_in.receiver_id,
            document_id=msg_in.document_id,
            content=msg_in.content
        )
        db_msg = await self.msg_repo.create(db_msg)
        db_msg.document = doc

        return db_msg
    

    async def get_conversation(self, user_a: int, user_b: int):
        return await self.msg_repo.get_conversation(user_a, user_b)


    async def is_user_receiver_of_document(self, user_id: int, document_id: int) -> bool:
        return await self.msg_repo.is_receiver(document_id, user_id)
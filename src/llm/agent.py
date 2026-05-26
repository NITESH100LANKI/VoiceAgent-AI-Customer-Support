"""
LLM Agent with RAG Tool Integration

This module defines the customer support agent that uses a Language Model
with Retrieval-Augmented Generation (RAG) capabilities.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import logging
import os
from dotenv import load_dotenv

# Load env variables at module load
load_dotenv()

from langchain_core.tools import Tool
from langchain_core.prompts import PromptTemplate
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

# LangGraph for modern ReAct agent implementation
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# For RAG ingestion
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """
    Abstract base class for LLM agents.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the agent.
        """
        self.config = config or {}
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the agent with LLM and tools."""
        pass
    
    @abstractmethod
    async def process_query(self, text: str, **kwargs) -> str:
        """Process a text query and return a response."""
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """Cleanup resources."""
        pass


class CustomerSupportAgent(BaseAgent):
    """
    Customer Support Agent implementation.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.llm = None
        self.agent_executor = None
        self.collection = None
        self.chroma_client = None
        self.memory = None
        
    async def initialize(self) -> None:
        """Initialize the customer support agent components with dynamic LLM configuration."""
        try:
            logger.info("Initializing Customer Support Agent...")
            
            # Determine which LLM to use based on available API keys
            openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
            google_key = os.getenv("GOOGLE_API_KEY")
            
            def is_valid_key(key):
                return key and not any(placeholder in key.lower() for placeholder in ["your_", "placeholder", "key_here"])

            if is_valid_key(openai_key):
                logger.info("Initializing OpenAI LLM...")
                model_name = os.getenv("LLM_MODEL") or self.config.get("model") or "gpt-4o-mini"
                if model_name == "llama3.2":
                    model_name = "gpt-4o-mini"
                self.llm = ChatOpenAI(model=model_name, temperature=0.7, api_key=openai_key)
            elif is_valid_key(google_key):
                logger.info("Initializing Google Gemini LLM...")
                model_name = os.getenv("LLM_MODEL") or self.config.get("model") or "gemini-2.5-flash"
                if model_name == "llama3.2":
                    model_name = "gemini-2.5-flash"
                self.llm = ChatGoogleGenerativeAI(model=model_name, temperature=0.7, google_api_key=google_key)
            else:
                logger.info("Initializing Ollama LLM (llama3.2) as fallback...")
                model_name = os.getenv("LLM_MODEL") or self.config.get("model") or "llama3.2"
                self.llm = ChatOllama(model=model_name, temperature=0.7)
            
            # Set up the knowledge base/vector store (ChromaDB)
            await self._setup_knowledge_base()
            
            # Initialize Memory Saver for conversational memory
            self.memory = MemorySaver()
            
            # Create tools including the RAG search tool
            tools = await self._create_tools()
            
            # Create the ReAct agent
            await self._create_agent(tools)
            
            self.is_initialized = True
            logger.info("Customer Support Agent initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize Customer Support Agent: {str(e)}")
            raise
    
    async def _setup_knowledge_base(self) -> None:
        """
        Set up the knowledge base for RAG using ChromaDB.
        """
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            import os
            import hashlib
            
            db_path = "./data/chroma_db"
            os.makedirs(db_path, exist_ok=True)
            
            self.chroma_client = chromadb.PersistentClient(path=db_path)
            collection_name = "customer_support_kb"
            
            try:
                self.collection = self.chroma_client.get_collection(collection_name)
                if self.collection.count() > 0:
                    return
            except Exception:
                self.collection = self.chroma_client.create_collection(
                    name=collection_name,
                    metadata={"description": "Customer support knowledge base"}
                )
            
            knowledge_documents = self._get_customer_support_documents()
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            
            documents, metadatas, ids = [], [], []
            for i, doc_data in enumerate(knowledge_documents):
                doc_id = f"doc_{i}_{hashlib.md5(doc_data['content'].encode()).hexdigest()[:8]}"
                documents.append(doc_data['content'])
                metadatas.append({
                    'category': doc_data['category'],
                    'title': doc_data['title'],
                    'doc_id': doc_id
                })
                ids.append(doc_id)
            
            self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
            logger.info(f"Successfully ingested {len(documents)} documents into ChromaDB")
            
        except Exception as e:
            logger.error(f"Error setting up knowledge base: {str(e)}")
            raise
            
    async def ingest_pdf(self, pdf_path: str) -> bool:
        """Ingest a PDF file into the knowledge base."""
        if self.collection is None:
            return False
            
        try:
            logger.info(f"Ingesting PDF: {pdf_path}")
            loader = PyPDFLoader(pdf_path)
            docs = loader.load()
            
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = text_splitter.split_documents(docs)
            
            documents, metadatas, ids = [], [], []
            import hashlib
            for i, split in enumerate(splits):
                doc_id = f"pdf_{hashlib.md5(split.page_content.encode()).hexdigest()[:8]}"
                documents.append(split.page_content)
                metadatas.append({
                    'category': 'pdf_upload',
                    'title': os.path.basename(pdf_path),
                    'doc_id': doc_id,
                    'page': split.metadata.get('page', 0)
                })
                ids.append(doc_id)
            
            self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
            logger.info(f"Successfully ingested {len(documents)} chunks from PDF into ChromaDB")
            return True
        except Exception as e:
            logger.error(f"Error ingesting PDF: {str(e)}")
            return False
    
    def _get_customer_support_documents(self) -> List[Dict[str, str]]:
        """Predefined customer support knowledge base."""
        return [
            {
                "title": "Return Policy Overview",
                "category": "returns",
                "content": "We offer a 30-day return policy for all products purchased from our store. Items must be in original condition with all tags and packaging intact. Returns are processed within 5-7 business days of receiving the returned item. Refunds are issued to the original payment method."
            },
            {
                "title": "Return Process Steps",
                "category": "returns", 
                "content": "To initiate a return: 1) Log into your account and go to Order History, 2) Select the order and click 'Return Items', 3) Choose the items to return and reason, 4) Print the prepaid return label, 5) Pack items securely and attach the label, 6) Drop off at any UPS location or schedule pickup."
            },
            {
                "title": "Non-Returnable Items",
                "category": "returns",
                "content": "The following items cannot be returned: personalized or customized products, perishable goods, digital downloads, gift cards, intimate apparel, and items marked as final sale. Health and safety regulations prevent returns of opened cosmetics and personal care items."
            },
            {
                "title": "Shipping Methods and Times",
                "category": "shipping",
                "content": "We offer multiple shipping options: Standard shipping (5-7 business days, free on orders over $50), Express shipping (2-3 business days, $12.99), Next-day shipping (1 business day, $24.99). All orders placed before 2 PM EST ship the same day."
            },
            {
                "title": "International Shipping",
                "category": "shipping",
                "content": "We ship internationally to over 50 countries. International shipping takes 7-14 business days via DHL Express. Shipping costs vary by destination and are calculated at checkout. Customers are responsible for customs fees and import duties. Some restrictions apply to certain products and countries."
            },
            {
                "title": "Order Tracking",
                "category": "shipping",
                "content": "Once your order ships, you'll receive a tracking number via email. Track your package using the tracking number on our website or the carrier's website. You can also track orders by logging into your account and viewing Order History. Tracking updates may take 24 hours to appear."
            },
            {
                "title": "Contact Information",
                "category": "support",
                "content": "Customer support is available 24/7 via multiple channels: Phone: 1-800-HELP-NOW (1-800-435-7669), Email: support@company.com, Live chat on our website (available 6 AM - 12 AM EST), or submit a support ticket through your account dashboard."
            },
            {
                "title": "Response Times",
                "category": "support",
                "content": "Our support team response times: Live chat - immediate during business hours, Phone support - average wait time under 3 minutes, Email support - response within 4 hours during business days, Support tickets - response within 24 hours. Premium customers receive priority support with faster response times."
            },
            {
                "title": "Product Warranty",
                "category": "warranty",
                "content": "All products come with a manufacturer's warranty. Electronics have 1-year warranty covering defects and malfunctions. Apparel and accessories have 90-day warranty against material defects. Warranty claims require proof of purchase and must be initiated within the warranty period."
            },
            {
                "title": "Technical Support",
                "category": "technical",
                "content": "Free technical support is available for all electronic products. Our certified technicians provide assistance with setup, troubleshooting, and software issues. Technical support is available Monday-Friday 8 AM - 8 PM EST via phone or email. We also offer remote assistance for compatible devices."
            },
            {
                "title": "Account Management",
                "category": "account",
                "content": "Manage your account online: Update personal information and addresses, view order history and tracking, manage payment methods, set communication preferences, download invoices and receipts. Account changes may take up to 24 hours to reflect across all systems."
            },
            {
                "title": "Order Modifications",
                "category": "orders",
                "content": "Orders can be modified or canceled within 1 hour of placement if not yet processed. Contact customer service immediately to make changes. Once an order is processed and shipped, it cannot be modified. You can return unwanted items following our return policy."
            },
            {
                "title": "Payment Methods",
                "category": "payment",
                "content": "We accept all major credit cards (Visa, MasterCard, American Express, Discover), PayPal, Apple Pay, Google Pay, and Buy Now Pay Later options through Klarna and Afterpay. Gift cards and store credit can also be used for purchases. Payment is processed securely using 256-bit SSL encryption."
            },
            {
                "title": "Billing and Invoices",
                "category": "billing",
                "content": "Billing occurs when your order ships. You'll receive an email confirmation with invoice details. Invoices are available in your account under Order History. For business purchases, we can provide detailed invoices with tax information. Contact our billing department for any payment disputes or questions."
            },
            {
                "title": "Product Availability",
                "category": "products",
                "content": "Product availability is updated in real-time on our website. If an item shows as 'In Stock', it's available for immediate shipping. 'Limited Stock' means fewer than 10 items remaining. 'Pre-order' items will ship on the specified release date. Out of stock items can be added to your wishlist for restock notifications."
            },
            {
                "title": "Size and Fit Guide",
                "category": "products",
                "content": "Each product page includes detailed size charts and fit information. For apparel, we recommend checking measurements against our size guide rather than relying on size labels from other brands. If you're between sizes, we generally recommend sizing up. Our customer service team can provide personalized fit recommendations."
            }
        ]
    
    async def _create_tools(self) -> List[Tool]:
        """Create tools including the RAG search tool."""
        try:
            rag_tool = Tool(
                name="knowledge_search",
                description="Search the customer support knowledge base for information about returns, shipping, payment, warranty, account management, and orders.",
                func=self._rag_search
            )
            return [rag_tool]
        except Exception as e:
            logger.error(f"Error creating tools: {str(e)}")
            raise
    
    async def _rag_search(self, query: str) -> str:
        """Embedding-based retrieval from ChromaDB."""
        if self.collection is None:
            return "Knowledge base not available."
        
        try:
            # ChromaDB query is synchronous, but we wrap it in an async method for compatibility
            results = self.collection.query(
                query_texts=[query],
                n_results=3,
                include=['documents', 'metadatas', 'distances']
            )
            
            if not results['documents'] or not results['documents'][0]:
                return "No relevant information found."
                
            formatted = []
            for doc, meta, dist in zip(results['documents'][0], results['metadatas'][0], results['distances'][0]):
                formatted.append(f"**{meta['title']}** (Category: {meta['category']})\n{doc}")
            
            return "\n\n---\n\n".join(formatted)
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return f"Search error: {str(e)}"
    
    async def _create_agent(self, tools: List[Tool]) -> None:
        """Create the ReAct agent using LangGraph."""
        try:
            # We remove the modifier keyword argument entirely to bypass the version crash.
            self.agent_executor = create_react_agent(self.llm, tools, checkpointer=self.memory)
        except Exception as e:
            logger.error(f"Error creating agent: {str(e)}")
            raise

    async def process_query(self, text: str, **kwargs) -> str:
        """Process query with a Graceful Fallback for JSON leakage."""
        if not self.is_initialized:
            raise RuntimeError("Agent not initialized")
        
        session_id = kwargs.get("session_id", "default_session")
        language = kwargs.get("language", "en")
        
        # Inject system instructions for emotion and language
        instruction = (
            f"[SYSTEM: The user is speaking in language '{language}'. You MUST reply in the same language. "
            f"You MUST start your response with an emotion tag like [happy], [empathetic], [apologetic], or [neutral].]\n\n"
            f"User: {text}"
        )
        
        try:
            # 1. Attempt standard agent execution
            config = {"configurable": {"thread_id": session_id}}
            result = await self.agent_executor.ainvoke({"messages": [("user", instruction)]}, config=config)
            output = result["messages"][-1].content
            
            # Handle Gemini returning content as a list of parts
            if isinstance(output, list):
                output = " ".join(str(part) for part in output)
            elif not isinstance(output, str):
                output = str(output)
            
            # 2. Intercept JSON tool call leakage (Graceful Fallback)
            if '{"name":' in output and '"parameters":' in output:
                logger.warning("Agent leaked JSON. Triggering Graceful Fallback Recovery...")
                
                # Manual RAG lookup
                kb_info = await self._rag_search(text)
                
                # Direct LLM call to synthesize a natural response from the context
                prompt = (
                    f"User asked: {text}\n\n"
                    f"Knowledge Base Context:\n{kb_info}\n\n"
                    "Respond to the user naturally based on the context above. Do NOT use JSON."
                )
                fallback_response = await self.llm.ainvoke(prompt)
                return fallback_response.content
                
            return output
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            return "I apologize, but I encountered an error finding an answer for you."
    
    async def cleanup(self) -> None:
        """Cleanup agent resources."""
        try:
            if hasattr(self, 'chroma_client') and hasattr(self.chroma_client, 'close'):
                self.chroma_client.close()
            self.llm = None
            self.agent_executor = None
            self.is_initialized = False
            logger.info("Agent resources cleaned up.")
        except Exception as e:
            logger.error(f"Error during agent cleanup: {str(e)}")
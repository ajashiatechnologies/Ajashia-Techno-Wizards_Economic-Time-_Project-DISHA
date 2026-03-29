import chromadb
from chromadb.utils import embedding_functions
import os
import json
from dotenv import load_dotenv

load_dotenv()

CHROMA_PATH = "db/chroma"

# Sample company knowledge base
# In production this would be real PDFs — for demo this is curated knowledge
COMPANY_DOCUMENTS = [
    {
        "id": "reliance_q3_2024",
        "ticker": "RELIANCE.NS",
        "type": "earnings",
        "content": """Reliance Industries Q3 FY2024 Results:
        Revenue grew 11% YoY to Rs 2.34 lakh crore. Jio Platforms added 12.3 million 
        subscribers this quarter, total subscriber base now at 478 million. 
        Retail segment revenue up 18% driven by fashion and grocery verticals.
        O2C segment margins improved on better product mix. Net profit Rs 17,265 crore.
        Management commentary: Chairman Mukesh Ambani highlighted that new energy 
        business investments are on track. Green hydrogen plant expected by 2025.
        Debt reduced by Rs 15,000 crore this quarter. Strong free cash flow generation."""
    },
    {
        "id": "hdfcbank_q3_2024",
        "ticker": "HDFCBANK.NS",
        "type": "earnings",
        "content": """HDFC Bank Q3 FY2024 Results:
        Net interest income grew 24% YoY to Rs 28,471 crore post merger integration.
        Gross NPA ratio at 1.26%, improved from 1.34% last quarter.
        CASA ratio at 38.2%, management targeting 40% by FY25.
        Loan book grew 62% YoY including merger effect, organic growth at 16%.
        Management commentary: MD Sashidhar Jagdishan said deposit mobilization 
        remains top priority. LCR ratio improved to 112%. 
        Branch expansion: 300 new branches added in semi-urban and rural areas.
        Credit card spends grew 28% YoY. Digital transactions at 93% of total."""
    },
    {
        "id": "infy_q3_2024",
        "ticker": "INFY.NS",
        "type": "earnings",
        "content": """Infosys Q3 FY2024 Results:
        Revenue at $4.656 billion, grew 1.0% YoY in constant currency.
        Operating margin at 20.5%, within guidance band.
        Large deal wins: $3.2 billion TCV in Q3, strong pipeline in BFSI and retail.
        Attrition reduced to 12.9% from 17.3% a year ago — significant improvement.
        Management commentary: CEO Salil Parekh raised FY24 revenue guidance to 
        1.5-2.0% in constant currency. AI and GenAI practice seeing strong demand.
        Headcount reduced by 6,000 due to optimization. 
        Europe weakness persists but North America showing recovery signs."""
    },
    {
        "id": "tcs_q3_2024",
        "ticker": "TCS.NS",
        "type": "earnings",
        "content": """TCS Q3 FY2024 Results:
        Revenue at Rs 59,692 crore, grew 4.0% YoY. Dollar revenue $7.17 billion.
        Operating margin at 24.5%, best in class among large IT peers.
        Order book TCV at $8.1 billion, all-time high for Q3.
        BFSI vertical muted but manufacturing and retail growing.
        Management commentary: CEO K Krithivasan said demand environment stabilizing.
        AI capabilities being embedded across all service lines.
        Employee count at 603,305, voluntary attrition at 13.3%.
        Dividend announced Rs 27 per share. Strong cash generation continues."""
    },
    {
        "id": "icicibank_q3_2024",
        "ticker": "ICICIBANK.NS",
        "type": "earnings",
        "content": """ICICI Bank Q3 FY2024 Results:
        Net profit grew 24% YoY to Rs 10,272 crore — best ever quarterly profit.
        Net interest margin at 4.43%, among highest in banking sector.
        Gross NPA improved to 2.30% from 3.07% year ago — asset quality stellar.
        Retail loan growth at 18.7% YoY. Personal loans and credit cards robust.
        Management commentary: MD Sandeep Bakhshi highlighted digital leadership.
        iMobile Pay app crosses 10 million non-ICICI Bank customer users.
        Capital adequacy ratio at 16.8%, well above regulatory minimum.
        Provisions coverage ratio at 82.8% — conservative provisioning maintained."""
    },
    {
        "id": "sbin_bulk_deal_2024",
        "ticker": "SBIN.NS",
        "type": "bulk_deal",
        "content": """SBI Bulk Deal Alert - March 2024:
        Foreign Institutional Investor (FII) Govt of Singapore purchased 2.3 crore 
        shares of State Bank of India at Rs 748 per share on March 15, 2024.
        Total deal value: Rs 1,720 crore. This represents significant institutional 
        confidence in SBI's growth trajectory.
        SBI recent developments: Net profit grew 35% YoY in Q3. 
        Loan growth at 14.5%. Rural and MSME lending accelerating.
        Home loan market share at 34%. Digital transactions up 42% YoY."""
    },
    {
        "id": "bajfinance_q3_2024",
        "ticker": "BAJFINANCE.NS",
        "type": "earnings",
        "content": """Bajaj Finance Q3 FY2024 Results:
        AUM grew 35% YoY to Rs 3.47 lakh crore — strong momentum continues.
        New loans booked: 9.49 million, up 21% YoY.
        Gross NPA at 0.95%, Net NPA at 0.37% — best in class asset quality.
        Net interest income grew 28% to Rs 8,013 crore.
        Management commentary: MD Rajeev Jain said company on track for 
        Rs 4 lakh crore AUM by FY25. 
        New businesses: Bajaj Housing Finance IPO planned. 
        B2B embedded finance partnerships with 1.5 lakh merchants."""
    },
    {
        "id": "lt_order_wins_2024",
        "ticker": "LT.NS",
        "type": "signal",
        "content": """Larsen & Toubro Major Order Wins Q3 FY2024:
        Order inflows at Rs 1.01 lakh crore for 9M FY24, up 25% YoY — record high.
        Major wins: Rs 8,400 crore hydrocarbon project in Middle East.
        Rs 6,200 crore data center project from hyperscaler in India.
        Rs 4,800 crore metro rail project in South India.
        Management commentary: CEO SN Subrahmanyan stated order pipeline of 
        Rs 8.5 lakh crore remains robust. Infrastructure super-cycle in India underway.
        International orders at 33% of total. Middle East and Africa strong.
        Technology services segment growing at 20%+ driven by AI projects."""
    },
    {
        "id": "wipro_q3_2024",
        "ticker": "WIPRO.NS",
        "type": "earnings",
        "content": """Wipro Q3 FY2024 Results:
        Revenue at $2.656 billion, declined 1.7% QoQ — demand headwinds persist.
        IT services revenue guidance for Q4: $2.6-2.656 billion — flat to slightly down.
        Operating margin at 16.0%, improved 40 bps QoQ due to cost optimization.
        Large deal wins at $1.1 billion TCV — recovery visible.
        Management commentary: CEO Thierry Delaporte said macro environment 
        remains challenging but green shoots visible in BFSI and healthcare.
        Headcount reduced by 4,700. Pyramid optimization underway.
        GenAI practice: 30,000 employees trained, 70 active client projects."""
    },
    {
        "id": "axisbank_q3_2024",
        "ticker": "AXISBANK.NS",
        "type": "earnings",
        "content": """Axis Bank Q3 FY2024 Results:
        Net profit grew 4% YoY to Rs 6,071 crore — slight miss on estimates.
        Net interest margin compressed to 4.01% from 4.26% — key concern.
        Gross NPA improved to 1.58% — asset quality remains strong.
        Loan growth at 14% YoY. Retail loans driving growth.
        Management commentary: MD Amitabh Chaudhry said NIM compression 
        is temporary due to merger integration costs from Citibank acquisition.
        Credit card business now #3 in India by spends post Citi merger.
        Cost-to-income ratio elevated at 62% — target to bring below 58% by FY25."""
    }
]

def get_chroma_client():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client

def setup_vectorstore():
    print("🔧 Setting up ChromaDB vectorstore...")
    client = get_chroma_client()

    # Use default embedding (no API key needed)
    collection = client.get_or_create_collection(
        name="disha_knowledge",
        metadata={"hnsw:space": "cosine"}
    )

    # Check if already populated
    if collection.count() > 0:
        print(f"  ✅ Collection already has {collection.count()} documents")
        return collection

    print(f"  📄 Indexing {len(COMPANY_DOCUMENTS)} documents...")

    ids = [doc["id"] for doc in COMPANY_DOCUMENTS]
    documents = [doc["content"] for doc in COMPANY_DOCUMENTS]
    metadatas = [
        {
            "ticker": doc["ticker"],
            "type": doc["type"]
        }
        for doc in COMPANY_DOCUMENTS
    ]

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )

    print(f"  ✅ {collection.count()} documents indexed successfully")
    return collection

def query_knowledge(query: str, ticker: str = None, n_results: int = 3):
    """Query the knowledge base"""
    client = get_chroma_client()
    collection = client.get_or_create_collection(name="disha_knowledge")

    where = {"ticker": ticker} if ticker else None

    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection.count()),
        where=where
    )

    return results

if __name__ == "__main__":
    print("🚀 DISHA RAG Pipeline starting...")
    collection = setup_vectorstore()

    # Test query
    print("\n🔍 Testing retrieval...")
    results = query_knowledge("What did HDFC Bank say about deposits?")

    print("\nQuery: 'What did HDFC Bank say about deposits?'")
    print("Top result:")
    if results["documents"][0]:
        print(f"  Source: {results['ids'][0][0]}")
        print(f"  Preview: {results['documents'][0][0][:200]}...")
    print("\n✅ RAG pipeline ready!")
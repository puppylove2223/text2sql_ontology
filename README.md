# Ontology Text2SQL - Northwind Product Analysis

A comprehensive MCP (Model Context Protocol) server that enables natural language queries against the Northwind database, with advanced product pairing analysis and semantic understanding capabilities.

## 🚀 Quick Start

This repository provides a 3-step process to analyze product relationships and generate insights using natural language queries.

## 📋 Prerequisites

- Python 3.9+
- Cursor IDE with MCP support
- `northwind.db` (included in this repository)

## 🛠️ Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd ontology-text2sql
```

2. No external packages required - uses only Python standard library.

## 🔧 Configuration

### Configure Cursor MCP Server

Create or update `.cursor/mcp.json` in your project root:

```json
{
  "mcpServers": {
    "ontology-text2sql": {
      "command": "py",
      "args": ["-3", "-u", "mcp_server.py"]
    }
  }
}
```

**Note:** If Cursor asks for permissions, allow it. After editing, toggle the server off/on or Reload Window.

## 📊 3-Step Analysis Process

### Step #1 - Database Connection & Setup
Connect to the Northwind database and establish the MCP server connection.

**What happens:** The MCP server provides two main tools:
- `echo`: Returns provided text (for testing)
- `sql`: Runs read-only SELECT queries against `northwind.db`

**Sample Setup Query:**
```
Show me all available product categories in the database
```

### Step #2 - Product Description Analysis
Use product descriptions combined with database queries to understand product characteristics and relationships.

**Sample Question:**
> "Considering the @product_description.json and the northwind database - Which products can be paired with Chai for a cozy winter afternoon promotion?"

**What this reveals:**
- Product descriptions and characteristics
- Category relationships
- Pricing information
- Semantic understanding of product uses

**Example Analysis:**
- Chai: "Start your morning with the warm, comforting flavors of Chai, a spiced black tea blend with cardamom, cinnamon, and ginger. Perfect for a cozy breakfast or a mid-afternoon pick-me-up."
- Teatime Chocolate Biscuits: "Rich chocolate biscuits, ideal for tea time, desserts, or sweet snacking."
- Scottish Longbreads: "Buttery, crisp cookies perfect for tea time or sweet snacking."

### Step #3 - Product Pairing Analysis
Leverage the product pairings data to identify data-driven and semantic relationships between products.

**Sample Question:**
> "Which products can be paired with Chai for a cozy winter afternoon promotion? You can use other tools if you need it. Use @product_pairings.json and other tools as necessary"

**What this reveals:**
- Data-driven pairings (based on actual customer purchase patterns)
- Semantic pairings (based on logical product relationships)
- Relationship types and confidence levels

**Example Results:**
```json
{
  "product_name": "Chai",
  "product_id": 1,
  "pairs_with": [
    {
      "product_name": "Teatime Chocolate Biscuits",
      "product_id": 19,
      "relationship": "data-driven"
    },
    {
      "product_name": "Scottish Longbreads", 
      "product_id": 68,
      "relationship": "semantic only"
    }
  ]
}
```

## 📁 Repository Structure

```
ontology-text2sql/
├── mcp_server.py              # Main MCP server implementation
├── northwind.db               # SQLite database with Northwind data
├── northwind_ontology_v2.jsonld  # Database schema ontology
├── product_description.json   # Product descriptions and use cases
├── product_pairings.json      # Data-driven and semantic product pairings
├── questions.json            # Sample questions and expected formats
├── update_pairings.py        # Script to generate product pairings
├── requirements.txt          # Python dependencies
├── tests/
│   └── quick_test.py         # Test script for MCP server
└── lib/                      # Frontend visualization libraries
    ├── bindings/
    ├── tom-select/
    └── vis-9.1.2/
```

## 🎯 Sample Questions & Use Cases

### Product Analysis
- "What are the most expensive products in each category?"
- "Which products have the highest stock levels?"
- "Show me all beverages and their pricing"

### Product Pairing Analysis
- "Which products pair well with coffee for a morning promotion?"
- "What desserts complement our wine selection?"
- "Find products that work well together for a holiday gift basket"

### Business Intelligence
- "Which product categories have the most variety?"
- "What are the price ranges for confectionery items?"
- "Show me products that could work for seasonal promotions"

### Semantic Analysis
- "Find products that are semantically similar to chocolate"
- "Which products would work well for a breakfast promotion?"
- "What products complement each other for afternoon tea?"

## 🔍 Key Features

### Data-Driven Insights
- **Purchase Pattern Analysis**: Products that are frequently bought together
- **Category Relationships**: Understanding product groupings and hierarchies
- **Pricing Analysis**: Cost-based product comparisons

### Semantic Understanding
- **Product Descriptions**: Rich context about product uses and characteristics
- **Logical Pairings**: Products that make sense together based on use cases
- **Seasonal Context**: Understanding when products are most relevant

### Natural Language Queries
- **Flexible Querying**: Ask questions in plain English
- **Context-Aware**: System understands product relationships and business context
- **Multi-Source Analysis**: Combines database queries with semantic data

## 🧪 Testing

Run the test script to verify everything is working:

```bash
python tests/quick_test.py
```

## 🔒 Security Notes

- The `sql` tool only allows `SELECT` queries to keep the database safe
- If `northwind.db` is missing, `sql` returns an error
- All queries are read-only - no data modification possible

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source and available under the MIT License.

## 🆘 Support

If you encounter any issues:
1. Check that the MCP server is properly configured in Cursor
2. Verify that `northwind.db` is in the project root
3. Ensure Python 3.9+ is installed
4. Try the test script to verify functionality

---

**Ready to analyze product relationships with natural language queries!** 🚀
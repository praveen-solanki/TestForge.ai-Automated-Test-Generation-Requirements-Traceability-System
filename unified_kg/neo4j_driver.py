import sys
import os
from neo4j import GraphDatabase
import config

class Neo4jDriver:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Neo4jDriver, cls).__new__(cls)
            cls._instance._driver = None
        return cls._instance

    def connect(self):
        if self._driver is None:
            try:
                self._driver = GraphDatabase.driver(
                    config.NEO4J_URI,
                    auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
                )
                self._driver.verify_connectivity()
                self.run_schema_init()
            except Exception as e:
                print(f"CRITICAL ERROR: Could not connect to Neo4j at {config.NEO4J_URI}")
                print(f"Error details: {e}")
                print("Please ensure Neo4j is running. Install command: 'docker run -d --name neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/unified_kg neo4j'")
                sys.exit(1)

    def close(self):
        if self._driver:
            self._driver.close()
            self._driver = None

    def run_query(self, cypher, params=None):
        if self._driver is None: self.connect()
        with self._driver.session() as session:
            result = session.run(cypher, params or {})
            return [record for record in result]

    def upsert_node(self, label, match_props, set_props):
        match_clause = ", ".join([f"{k}: ${k}" for k in match_props.keys()])
        set_clause = ", ".join([f"n.{k} = ${k}" for k in set_props.keys()])
        cypher = f"MERGE (n:{label} {{{match_clause}}}) SET {set_clause} RETURN n"
        params = {**match_props, **set_props}
        return self.run_query(cypher, params)

    def upsert_edge(self, from_id, to_id, edge_type, props=None):
        # Using id property as internal identifier for matching
        cypher = (
            f"MATCH (a {{id: $from_id}}), (b {{id: $to_id}}) "
            f"MERGE (a)-[r:{edge_type}]->(b) "
            "SET r += $props "
            "RETURN r"
        )
        return self.run_query(cypher, {"from_id": from_id, "to_id": to_id, "props": props or {}})

    def run_schema_init(self):
        schema_path = os.path.join(os.path.dirname(__file__), "schema_init.cypher")
        if not os.path.exists(schema_path):
            return
        
        with open(schema_path, "r") as f:
            queries = f.read().split(";")
            for query in queries:
                query = query.strip()
                if query:
                    self.run_query(query)

driver = Neo4jDriver()

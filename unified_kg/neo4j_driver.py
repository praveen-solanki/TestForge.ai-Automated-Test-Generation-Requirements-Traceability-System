import sys
import os
import time
from neo4j import GraphDatabase
import config

class Neo4jDriver:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Neo4jDriver, cls).__new__(cls)
            cls._instance._driver = None
            cls._instance.project_id = "default"
        return cls._instance

    def set_project(self, project_id):
        self.project_id = project_id

    def _prefix_id(self, raw_id):
        """Ensures the ID is unique across projects by adding a prefix."""
        prefix = f"{self.project_id}:"
        if raw_id.startswith(prefix):
            return raw_id
        return f"{prefix}{raw_id}"

    def connect(self):
        if self._driver is None:
            try:
                self._driver = GraphDatabase.driver(
                    config.NEO4J_URI,
                    auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
                )
                self._driver.verify_connectivity()
            except Exception as e:
                print(f"CRITICAL ERROR: Could not connect to Neo4j at {config.NEO4J_URI}")
                print(f"Error details: {e}")
                sys.exit(1)

    def close(self):
        if self._driver:
            self._driver.close()
            self._driver = None

    def clear_database(self):
        """Wipes all data from the database. Critical for single-project model."""
        print(">>> WIPING GRAPH DATABASE...")
        if self._driver is None: self.connect()
        
        # Get counts before wipe for logging
        node_count_before = self.run_query("MATCH (n) RETURN count(n) as c")[0]['c']
        rel_count_before = self.run_query("MATCH ()-[r]->() RETURN count(r) as c")[0]['c']
        
        print(f"Pre-wipe state: {node_count_before} nodes, {rel_count_before} relationships.")
        
        # Perform wipe with multiple attempts to handle potential AuraDB latency or race conditions
        max_attempts = 3
        for attempt in range(max_attempts):
            self.run_query("MATCH (n) DETACH DELETE n")
            time.sleep(2) # Give it time to commit and reflect
            
            node_count_after = self.run_query("MATCH (n) RETURN count(n) as c")[0]['c']
            if node_count_after == 0:
                print(f"DATABASE WIPE SUCCESSFUL on attempt {attempt + 1}. Node count is now 0.")
                return True
            
            print(f"Attempt {attempt + 1} failed. {node_count_after} nodes still exist. Retrying...")
            time.sleep(1)

        node_count_after = self.run_query("MATCH (n) RETURN count(n) as c")[0]['c']
        if node_count_after > 0:
            remaining = self.run_query("MATCH (n) RETURN labels(n) as l, count(n) as c")
            raise RuntimeError(f"DATABASE WIPE FAILED: {node_count_after} nodes still exist. Labels: {remaining}")
            
        return True

    def run_query(self, cypher, params=None):
        if self._driver is None: self.connect()
        with self._driver.session() as session:
            # Note: project_id filtering is becoming less critical as we wipe,
            # but we keep it for logical consistency during a single run.
            if params is None: params = {}
            if "pid" not in params: params["pid"] = self.project_id
            
            result = session.run(cypher, params)
            return [record for record in result]

    def upsert_node(self, label, match_props, set_props):
        # We still include project_id for metadata/auditing, even in single-project mode.
        match_props = {**match_props, "project_id": self.project_id}
        
        match_clause = ", ".join([f"{k}: ${k}" for k in match_props.keys()])
        set_clause = ", ".join([f"n.{k} = ${k}" for k in set_props.keys()])
        cypher = f"MERGE (n:{label} {{{match_clause}}}) SET {set_clause} RETURN n"
        params = {**match_props, **set_props}
        return self.run_query(cypher, params)

    def upsert_edge(self, from_id, to_id, edge_type, props=None):
        cypher = (
            f"MATCH (a {{id: $from_id}}), (b {{id: $to_id}}) "
            f"MERGE (a)-[r:{edge_type}]->(b) "
            "SET r += $props "
            "RETURN r"
        )
        # Note: We removed project_id matching here to be simpler, 
        # since we know only one project exists.
        return self.run_query(cypher, {
            "from_id": from_id, 
            "to_id": to_id, 
            "props": props or {}
        })

    def run_schema_init(self):
        # Restore simple constraints since we only have one project at a time
        queries = [
            "CREATE CONSTRAINT Document_id_unique IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE",
            "CREATE CONSTRAINT File_id_unique IF NOT EXISTS FOR (f:File) REQUIRE f.id IS UNIQUE",
            "CREATE CONSTRAINT Function_id_unique IF NOT EXISTS FOR (fn:Function) REQUIRE fn.id IS UNIQUE",
            "CREATE CONSTRAINT Requirement_id_unique IF NOT EXISTS FOR (r:Requirement) REQUIRE r.id IS UNIQUE",
            "CREATE CONSTRAINT TestCase_id_unique IF NOT EXISTS FOR (tc:TestCase) REQUIRE tc.id IS UNIQUE",
            "CREATE CONSTRAINT Entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE"
        ]
        for q in queries:
            try:
                self.run_query(q)
            except:
                pass

driver = Neo4jDriver()

"""
add_province_kg.py
==================
Pushes Province nodes and BELONGS_TO_PROVINCE edges into Neo4j without
re-running the full load_kg pipeline. Safe to run multiple times (uses MERGE).

Usage:
    python src/dataset/add_province_kg.py
"""

import os, sys, logging
import geopandas as gpd
from neo4j import GraphDatabase

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-7s  %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GPKG_PATH = os.path.join(BASE_DIR, "data", "processed", "greengrid_full.gpkg")

NEO4J_URI  = os.getenv("NEO4J_URI",  "neo4j+s://14361706.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USER", "14361706")
NEO4J_PASS = os.getenv("NEO4J_PASS", "SWxo6d9xO3xKXNZGrxKyQsY6tQ-drdTdl8sYdTLUbKo")

log.info("Reading municipalities from %s ...", GPKG_PATH)
muni = gpd.read_file(GPKG_PATH, layer="municipalities")

if "provincie_naam" not in muni.columns:
    log.error("provincie_naam column missing — run src/dataset/add_provinces.py first")
    sys.exit(1)

log.info("Connecting to Neo4j ...")
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))

with driver.session() as session:
    for prov_naam, group in muni.groupby("provincie_naam"):
        session.run("""
            MERGE (p:Province {naam: $naam})
            WITH p
            UNWIND $munis AS gn
            MATCH (m:Municipality {gemeente_naam: gn})
            MERGE (m)-[:BELONGS_TO_PROVINCE]->(p)
        """, naam=str(prov_naam), munis=list(group["gemeente_naam"]))
        log.info("  Province '%s' → %d municipalities", prov_naam, len(group))

driver.close()
log.info("Done — Province nodes and BELONGS_TO_PROVINCE edges written.")

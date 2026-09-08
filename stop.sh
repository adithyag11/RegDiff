#!/bin/bash
# Stops the backend and frontend. Databases (Docker) are left running by default since they
# hold the ingested data — pass --all to stop those too.
cd "$(dirname "$0")"

lsof -ti:8000 -sTCP:LISTEN | xargs -r kill
lsof -ti:5173 -sTCP:LISTEN | xargs -r kill
echo "Backend and frontend stopped."

if [ "$1" = "--all" ]; then
  docker-compose down
  echo "Neo4j and Qdrant stopped."
fi

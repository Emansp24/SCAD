#!/usr/bin/env bash
# usage: ./run_test.sh <V1Student|V2Student> <users>
CLASS=$1; USERS=$2
cd "$(dirname "$0")"
uvicorn app:app --port 8000 --log-level warning & SRV=$!
sleep 2
locust -f locustfile.py $CLASS --headless --host http://127.0.0.1:8000 \
  -u $USERS -r 50 -t 40s --csv results/${CLASS}_${USERS} --html results/${CLASS}_${USERS}.html --only-summary
[ "$CLASS" = "V2Student" ] && curl -s http://127.0.0.1:8000/v2/stats > results/${CLASS}_${USERS}_queue.json
kill $SRV; wait $SRV 2>/dev/null

#!/usr/bin/env bash
# usage: ./run_test.sh <PollUser|SSEUser> <users>
CLASS=$1; USERS=$2
cd "$(dirname "$0")"
uvicorn app:app --port 8001 --log-level warning & SRV=$!
sleep 2
locust -f locustfile.py $CLASS --headless --host http://127.0.0.1:8001 \
  -u $USERS -r 50 -t 40s --csv results/${CLASS}_${USERS} --csv-full-history --html results/${CLASS}_${USERS}.html --only-summary
kill $SRV; wait $SRV 2>/dev/null

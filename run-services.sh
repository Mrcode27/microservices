#!/usr/bin/env bash
# Start the three microservices on this machine without Docker. Ctrl+C stops them.
# Then, in another terminal:  python frontend-tkinter/app.py
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" -m pip install -q flask requests
trap 'kill 0' EXIT
"$PY" python-services/product-service/app.py &
"$PY" python-services/order-service/app.py &
"$PY" python-services/customer-service/app.py &
sleep 2
echo
echo "Product Service:  http://localhost:5001/api/products"
echo "Order Service:    http://localhost:5002/api/orders"
echo "Customer Service: http://localhost:5003/api/customers"
echo "Now start the desktop app:  $PY frontend-tkinter/app.py"
wait

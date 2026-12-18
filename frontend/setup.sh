#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "==> Installing dependencies..."
npm install

echo "==> Running automated tests..."
npm test

echo "==> Building production bundle..."
npm run build

echo "==> PayShield AI Frontend setup complete! Run 'npm run dev' to start."

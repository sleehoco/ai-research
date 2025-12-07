# Hosting Research Agent on Unraid with Cloudflare

This guide explains how to host the Research Agent on your Unraid server and expose it securely using Cloudflare Tunnel.

## Prerequisites

1.  **Unraid Server** with Docker enabled.
2.  **Docker Compose Manager** plugin installed (recommended) OR access to the terminal.
3.  **Cloudflare Account** and a domain name managed by Cloudflare.

## Step 1: Transfer Files to Unraid

1.  Create a directory on your Unraid server, e.g., `/mnt/user/appdata/research-agent`.
2.  Copy the entire `research-agent` folder contents to this directory.
    *   You should have `backend/`, `frontend/`, and `docker-compose.yml` in the root of this folder.

## Step 2: Configure Environment

1.  Create a `.env` file in the same directory as `docker-compose.yml`.
2.  Add your API keys:

```env
OPENAI_API_KEY=sk-your-openai-key
KAGI_API_KEY=your-kagi-key (optional, remove if not using)
```

## Step 3: Start the Application

### Option A: Using Docker Compose Manager Plugin
1.  Go to the **Docker** tab in Unraid.
2.  Scroll down to **Compose**.
3.  Click **Add New Stack**, name it `research-agent`.
4.  Point it to your directory or copy-paste the contents of `docker-compose.yml`.
5.  Click **Compose Up**.

### Option B: Using Terminal
1.  SSH into your Unraid server.
2.  Navigate to the directory: `cd /mnt/user/appdata/research-agent`.
3.  Run: `docker-compose up -d --build`.

## Step 4: Accessing the Application

### Local Access
If you uncommented the `ports` section in `docker-compose.yml`:
Open `http://<YOUR-UNRAID-IP>:8080` in your browser.

### Cloudflare Tunnel Setup (Recommended)

To expose the application to the internet securely without opening ports on your router:

#### Method 1: Using the Cloudflare Dashboard (Zero Trust)

1.  Log in to **Cloudflare Zero Trust** dashboard.
2.  Go to **Access** -> **Tunnels**.
3.  Create a new tunnel.
4.  Install the connector on your Unraid server (you can use the official `cloudflared` docker container from Community Applications).
    *   **Network Mode:** Use a custom docker network or "Host" mode if simplest, but for strict isolation, put it on the same bridge network as the agent.
    *   *Easier Path:* If you run `cloudflared` in the *same* docker-compose stack (uncomment the section in the file), it can talk to the containers by name.
5.  In the Cloudflare Dashboard, configure a **Public Hostname**:
    *   **Subdomain:** `research.yourdomain.com`
    *   **Service:** `HTTP`
    *   **URL:** `research-agent-frontend:80` (If running in same stack) OR `http://<UNRAID-IP>:8080` (If running `cloudflared` separately).

#### Method 2: Integrated Cloudflared Container

1.  Get your **Tunnel Token** from the Cloudflare Dashboard.
2.  Edit `docker-compose.yml`:
    *   Uncomment the `cloudflared` service section.
    *   Add `TUNNEL_TOKEN=ey...` to your `.env` file.
3.  Re-run `docker-compose up -d`.
4.  In Cloudflare Dashboard, configure the Public Hostname to point to `http://research-agent-frontend:80`.

## Troubleshooting

*   **WebSocket Errors:** If the "Live Activity" log doesn't update, ensure Cloudflare has **WebSockets enabled** (it is by default).
*   **502 Bad Gateway:** Check if the backend container is running (`docker logs research-agent-backend`). It might be crashing due to a missing API key.
*   **Build Failures:** Ensure the Unraid server has internet access to download Docker images and npm packages.

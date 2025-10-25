# CadQuery MCP Server - ngrok Setup Guide

This guide shows you how to make your CadQuery MCP server accessible via the internet using ngrok.

## 🚀 Quick Start

### Windows PowerShell
```powershell
# Make sure you have execution policy set
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Run the setup script
.\setup-ngrok.ps1
```

### Linux/Mac
```bash
# Make the script executable
chmod +x setup-ngrok.sh

# Run the setup script
./setup-ngrok.sh
```

## 📋 Prerequisites

1. **Docker** - Install from [docker.com](https://docker.com)
2. **ngrok Account** - Free account at [ngrok.com](https://ngrok.com)
3. **ngrok Authtoken** - Get yours from the [ngrok dashboard](https://dashboard.ngrok.com/get-started/your-authtoken)

## 🔧 Manual Setup

### Step 1: Get ngrok Authtoken
1. Sign up at [ngrok.com](https://ngrok.com)
2. Go to your [dashboard](https://dashboard.ngrok.com/get-started/your-authtoken)
3. Copy your authtoken

### Step 2: Configure Environment
Create a `.env` file (copy from `.env.example`):

```bash
# .env
NGROK_AUTHTOKEN=your_actual_authtoken_here

# Optional: Custom domain (paid plan only)
# NGROK_DOMAIN=your-domain.ngrok.io
```

### Step 3: Start Services

#### Option A: Docker with ngrok (Recommended)
```bash
docker-compose -f docker-compose.ngrok.yml --profile ngrok up -d
```

#### Option B: Custom Domain (Paid Plan)
```bash
docker-compose -f docker-compose.ngrok.yml --profile ngrok-sidecar up -d
```

#### Option C: Local ngrok
```bash
# Start CadQuery MCP server
docker-compose up -d cadquery-mcp

# Start ngrok locally (if installed)
ngrok http 8080
```

## 🌐 Access Your Server

Once running, your server will be accessible at:

- **ngrok URL**: `https://random-words.ngrok.io/mcp`
- **ngrok Dashboard**: `http://localhost:4040`
- **Local URL**: `http://localhost:8080`

The exact ngrok URL will be shown in the setup script output or ngrok dashboard.

## 🔗 MCP Client Configuration

Configure your MCP client to use the ngrok URL:

```json
{
    "mcpServers": {
        "cadquery": {
            "url": "https://your-ngrok-url.ngrok.io/mcp",
            "transport": "http"
        }
    }
}
```

## 🧪 Test Connectivity

Run the test script to verify everything works:

```powershell
# PowerShell
.\test-ngrok.ps1

# Or with specific URL
.\test-ngrok.ps1 -NgrokUrl "https://your-ngrok-url.ngrok.io"
```

## 📊 Monitoring

### ngrok Dashboard
Visit `http://localhost:4040` to see:
- Active tunnels
- Request logs
- Connection stats
- Traffic information

### Docker Logs
```bash
# View all logs
docker-compose -f docker-compose.ngrok.yml logs -f

# View specific service logs
docker-compose -f docker-compose.ngrok.yml logs -f cadquery-mcp
docker-compose -f docker-compose.ngrok.yml logs -f ngrok
```

## 🔒 Security Considerations

### Free Plan Limitations
- Random URLs change each restart
- 40 connections per minute
- 1 tunnel at a time
- No custom domains

### Paid Plan Benefits
- Static domains (consistent URLs)
- Unlimited tunnels
- More connections
- Advanced security features

### Best Practices
1. **Use HTTPS** - ngrok automatically provides TLS
2. **Monitor usage** - Check ngrok dashboard regularly
3. **Restrict access** - Consider additional authentication for production
4. **Rotate authtokens** - Periodically update your ngrok authtoken

## 🛠 Troubleshooting

### Common Issues

**ngrok "authtoken not found"**
```bash
# Check your .env file
cat .env | grep NGROK_AUTHTOKEN
```

**"Tunnel not ready"**
- Wait a few more seconds for the tunnel to initialize
- Check docker logs: `docker-compose logs ngrok`

**"Connection refused"**
- Ensure CadQuery MCP server is running
- Check both containers are up: `docker-compose ps`

**"404 Not Found"**
- Verify the ngrok URL is correct
- Check the endpoint path: should be `/mcp`, `/health`, or `/info`

### Reset Everything
```bash
# Stop all services
docker-compose -f docker-compose.ngrok.yml down

# Remove containers (optional)
docker-compose -f docker-compose.ngrok.yml rm -f

# Start fresh
./setup-ngrok.sh  # or .\setup-ngrok.ps1 on Windows
```

## 📝 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MCP_TRANSPORT` | Transport protocol | `http` |
| `MCP_HOST` | Bind host | `0.0.0.0` |
| `MCP_PORT` | Bind port | `8080` |
| `NGROK_AUTHTOKEN` | ngrok authentication token | Required |
| `NGROK_DOMAIN` | Custom ngrok domain (paid) | Optional |
| `NGROK_REGION` | ngrok server region | `us` |

## 📚 Additional Resources

- [ngrok Documentation](https://ngrok.com/docs)
- [MCP Specification](https://modelcontextprotocol.io)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [CadQuery Documentation](https://cadquery.readthedocs.io/)
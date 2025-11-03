# GitHub Models Setup (FREE & FAST!)

GitHub Models provides **free access** to powerful AI models with **much faster** response times than local models.

## Step 1: Get GitHub Personal Access Token

1. Go to: https://github.com/settings/tokens
2. Click **"Generate new token"** → **"Generate new token (classic)"**
3. Give it a name: `GitHub Models Access`
4. Select scopes:
   - ✅ **repo** (if using private repos)
   - ✅ **read:user**
5. Click **"Generate token"**
6. **Copy the token** (starts with `ghp_...`)

## Step 2: Set the Token

### Option A: Environment Variable (Recommended)
```powershell
# Set permanently (restart PowerShell after)
[Environment]::SetEnvironmentVariable("GITHUB_TOKEN", "ghp_YOUR_TOKEN_HERE", "User")

# Or set for current session only
$env:GITHUB_TOKEN = "ghp_YOUR_TOKEN_HERE"
```

### Option B: Config File
Edit `config/config.yaml`:
```yaml
llm:
  provider: "github"
  github:
    api_key: "ghp_YOUR_TOKEN_HERE"  # Paste your token here
```

## Step 3: Choose Your Model

Available models (from your screenshot):
- **gpt-4o** - Most capable, best for complex tasks
- **gpt-4o-mini** - Fast, cheap, great for most tasks ✅ **RECOMMENDED**
- **gpt-3.5-turbo** - Fast, lightweight
- **Llama-3.2-90B-Vision-Instruct** - Open source, vision capable
- **Phi-3.5-mini-instruct** - Tiny, fast
- **Mistral** variants - Good balance

Edit `config/config.yaml`:
```yaml
llm:
  provider: "github"
  github:
    model: "gpt-4o-mini"  # Change this to any model above
```

## Step 4: Test It!

```powershell
# Quick test
python -c "from utils.ollama_client import get_llm_client; client = get_llm_client(); print(client.generate('Say hello'))"
```

## Speed Comparison

| Provider | Model | Response Time | Quality |
|----------|-------|---------------|---------|
| **Local Ollama** | llama3.2:1b | 30-120 sec | ⭐⭐⭐ |
| **GitHub Models** | gpt-4o-mini | 1-3 sec | ⭐⭐⭐⭐⭐ |
| **GitHub Models** | gpt-4o | 2-5 sec | ⭐⭐⭐⭐⭐ |

## Cost

- **GitHub Models**: FREE (with rate limits)
- **Local Ollama**: FREE (but slow on CPU)

## Rate Limits

GitHub Models free tier:
- **15 requests per minute**
- **150 requests per day**
- **1000 tokens per minute**

Perfect for development and testing!

## Troubleshooting

### Error: "Unauthorized"
- Check your `GITHUB_TOKEN` is set correctly
- Verify token has correct scopes
- Token should start with `ghp_`

### Error: "Model not found"
- Check model name matches exactly (case-sensitive)
- See available models: https://github.com/marketplace/models

### Still slow?
- Make sure `provider: "github"` in config.yaml
- Restart Python/Streamlit after changing config
- Check internet connection

## Next Steps

1. Set your GitHub token (Step 2)
2. Run ingestion: `python -m ingestion.main --repo-url <URL>`
3. Launch UI: `streamlit run ui/app.py`
4. Enjoy **FAST** responses! 🚀

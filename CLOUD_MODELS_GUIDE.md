# 🌐 Cloud LLM Models Setup Guide

## Available Cloud Model Options (No Downloads Required!)

### ✅ Option 1: Groq (RECOMMENDED - Best Balance)

**Why Groq?**
- ⚡ **Extremely fast** (faster than GitHub Models!)
- 🆓 **Free tier**: 30 requests/minute, 14,400/day
- 🦙 **Llama 3.1 70B** - Very powerful model
- 🚀 **No downloads** - Fully cloud-hosted

**Setup Steps:**

1. **Get API Key**
   - Go to: https://console.groq.com/keys
   - Sign up (free)
   - Click "Create API Key"
   - Copy the key (starts with `gsk_...`)

2. **Install Groq SDK**
   ```powershell
   pip install groq
   ```

3. **Update config.yaml**
   ```yaml
   llm:
     provider: "groq"  # Change this line
     
     groq:
       api_key: "gsk_..."  # Paste your key here
       model: "llama-3.1-70b-versatile"  # Or choose from below
       temperature: 0.1
       max_tokens: 2048
   ```

4. **Available Models**
   - `llama-3.1-70b-versatile` - Best quality (recommended)
   - `llama-3.1-8b-instant` - Faster, still good
   - `mixtral-8x7b-32768` - Great for long contexts

5. **Test**
   ```powershell
   python -c "from utils.ollama_client import get_llm_client; client = get_llm_client(); print(client.generate('Say hello'))"
   ```

6. **Start Streamlit**
   ```powershell
   streamlit run ui/app.py
   ```

---

### ✅ Option 2: Together AI (Great Alternative)

**Why Together AI?**
- 🦙 **Multiple Llama models** (3.1, 3.2, 3.3)
- 🆓 **Free tier**: $25 credits (lasts a while)
- 🌐 **Cloud-hosted** - No downloads

**Setup Steps:**

1. **Get API Key**
   - Go to: https://api.together.xyz/settings/api-keys
   - Sign up
   - Generate API key

2. **Install SDK** (uses OpenAI-compatible API)
   ```powershell
   pip install openai
   ```

3. **Update config.yaml**
   ```yaml
   llm:
     provider: "openai"  # Together uses OpenAI format
     
     openai:
       api_key: ""  # Set via env var instead
       base_url: "https://api.together.xyz/v1"
       model: "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo"
   ```

4. **Set Environment Variable**
   ```powershell
   $env:OPENAI_API_KEY = "your-together-api-key"
   ```

   Or add Groq as a new provider (I can add this if you want)

---

### ✅ Option 3: Replicate (Pay-as-you-go)

**Why Replicate?**
- 🦙 **Latest Llama models** (3.3-70B, Vision models)
- 💰 **Pay only for what you use** ($0.001 per request)
- 🌐 **Cloud-hosted**

**Setup:** (Let me know if you want detailed steps)

---

### ✅ Option 4: OpenRouter (Multi-Model Gateway)

**Why OpenRouter?**
- 🎯 **Access to 100+ models** (Llama, Claude, GPT, etc.)
- 🆓 **Some free models** available
- 💰 **Pay-per-use** for premium models
- 🌐 **No downloads**

**Setup:** (Let me know if you want detailed steps)

---

## 🚫 What's NOT Possible

**Ollama Cloud Hosting:** Ollama itself doesn't offer cloud hosting. It's designed for **local** model deployment only. That's why I'm recommending these alternatives that give you cloud-hosted Llama models.

---

## 📊 Comparison

| Provider | Speed | Free Tier | Daily Limit | Best For |
|----------|-------|-----------|-------------|----------|
| **Groq** | ⚡⚡⚡ Very Fast | ✅ Yes | 14,400 requests | **Best overall** |
| GitHub Models | ⚡⚡ Fast | ✅ Yes | 150 requests | Limited quota |
| Together AI | ⚡⚡ Fast | ✅ $25 credits | Based on credits | Good alternative |
| OpenRouter | ⚡⚡ Fast | ✅ Some models | Varies | Multi-model access |
| OpenAI | ⚡⚡⚡ Very Fast | ❌ Paid only | Based on plan | Production use |

---

## 🎯 My Recommendation

**Use Groq** because:
1. ✅ **Free tier is generous** (14,400 requests/day vs GitHub's 150)
2. ✅ **Extremely fast** (faster than most alternatives)
3. ✅ **Llama 3.1 70B** is very powerful
4. ✅ **Simple setup** (5 minutes)
5. ✅ **No downloads required**

---

## 🚀 Quick Start with Groq

```powershell
# 1. Install Groq
pip install groq

# 2. Get your API key from: https://console.groq.com/keys

# 3. Update config.yaml (I already added the section above)

# 4. Test it
python -c "from utils.ollama_client import get_llm_client; client = get_llm_client(); print(client.generate('Say hello'))"

# 5. Run Streamlit
streamlit run ui/app.py
```

That's it! You'll have **cloud-hosted Llama models** with **14,400 free requests per day**! 🎉

---

## Need Help?

Just let me know which option you want to use and I can help you set it up!

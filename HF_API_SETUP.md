# Hugging Face API Setup Guide

## Overview

Quantum Ledger v2 uses **Hugging Face free-tier Inference API** for AI-powered summaries. No local LLM installation required!

## What You Get

✅ **No Local Model Download** – Uses cloud-based inference  
✅ **Fast Summaries** – 2-5 seconds per summary  
✅ **Free-Tier API** – Generous usage limits  
✅ **No GPU Required** – Works on any machine  
✅ **Automatic Fallback** – Uses provided token if HF_TOKEN not set  

## Setup

### Option 1: Use Provided Token (Easiest)

The app comes with a default Hugging Face token pre-configured. Just run:

```bash
# No setup needed! Just start the app
python ui/main.py
```

The summaries will work immediately using the provided token.

### Option 2: Use Your Own Token (Recommended)

1. **Get a Hugging Face Token**:
   - Visit: https://huggingface.co/settings/tokens
   - Create a new token (read-only is fine)
   - Copy the token

2. **Set Environment Variable**:

   **Windows (PowerShell)**:
   ```powershell
   $env:HF_TOKEN = "hf_your_token_here"
   ```

   **Windows (Command Prompt)**:
   ```cmd
   set HF_TOKEN=hf_your_token_here
   ```

   **macOS/Linux**:
   ```bash
   export HF_TOKEN="hf_your_token_here"
   ```

3. **Run the App**:
   ```bash
   python ui/main.py
   ```

### Option 3: Permanent Setup (macOS/Linux)

Add to `~/.bashrc` or `~/.zshrc`:

```bash
export HF_TOKEN="hf_your_token_here"
```

Then reload:
```bash
source ~/.bashrc
```

## How It Works

1. **Configuration**: When the app starts, it checks for `HF_TOKEN` environment variable
2. **Fallback**: If not set, uses the default token included in the code
3. **API Call**: When you generate a summary, it calls Hugging Face API
4. **Response**: Gets the summary back in 2-5 seconds
5. **Display**: Shows the summary in the UI

## Troubleshooting

### "Error: huggingface_hub not installed"

Install the required library:
```bash
pip install huggingface-hub
```

### Summaries are slow

- First call may be slower (API warming up)
- Subsequent calls are faster (2-5 seconds)
- Check your internet connection

### "Error generating summary"

- Verify your HF token is valid
- Check internet connection
- Try with a shorter simulation (fewer paths)

### Rate limit exceeded

- The free-tier has generous limits (~1000 requests/day)
- Wait a few hours if you hit the limit
- Consider upgrading to a paid HF account

## API Model

The app uses **facebook/bart-large-cnn** for summarization:

- **Type**: Abstractive summarization
- **Training**: News articles (CNN/DailyMail)
- **Performance**: Excellent for financial reports
- **Speed**: ~2-5 seconds per summary
- **Accuracy**: High-quality summaries

## Limits & Quotas

**Free-Tier Limits**:
- ~1000 requests per day
- ~100 requests per hour
- Max input: 1024 characters
- Max output: 150 tokens

**For More**:
- Upgrade to Pro: https://huggingface.co/pricing
- Or use local models (requires GPU)

## Security

### Token Safety

✅ **Safe**: The default token is read-only and limited  
✅ **Safe**: Environment variables are not logged  
✅ **Safe**: Token is only used for API calls  

⚠️ **Warning**: Don't commit tokens to GitHub  
⚠️ **Warning**: Don't share tokens publicly  

### Best Practices

1. Use your own token (not the default) for production
2. Rotate tokens regularly
3. Use read-only tokens when possible
4. Never commit `.env` files to git

## Example Usage

### Generate Summary

1. Run simulation
2. Click "Generate AI Summary"
3. Wait 2-5 seconds
4. Summary appears in "Summary" tab

### Export with Summary

1. Generate summary (see above)
2. Click "Export to PDF"
3. PDF includes summary

## Advanced Configuration

### Change Model

Edit `backend/model_summary.py`:

```python
self.model_name = "facebook/bart-large-cnn"  # Change this line
```

Other options:
- `facebook/bart-large-cnn` (best for news/reports)
- `sshleifer/distilbart-cnn-12-6` (smaller, faster)
- `google/pegasus-cnn_dailymail` (alternative)

### Adjust Summary Length

Edit `backend/main.py` in the `generate_summary` endpoint:

```python
# Change max_length parameter
summary_text = summary_generator.generate_summary(
    result=result,
    max_length=200  # Increase for longer summaries
)
```

## Monitoring

### Check API Status

```bash
curl https://huggingface.co/api/status
```

### View Usage

Visit: https://huggingface.co/settings/billing/overview

## Support

### Hugging Face Resources

- **Docs**: https://huggingface.co/docs/hub/inference-api
- **Status**: https://status.huggingface.co/
- **Support**: https://huggingface.co/support

### Quantum Ledger Support

- See `README.md` for general help
- See `SETUP_GUIDE.md` for installation
- Check `TERMINAL_COMMANDS.md` for commands

## FAQ

**Q: Do I need internet?**  
A: Yes, for summaries. Simulations work offline.

**Q: Is the default token safe?**  
A: Yes, it's read-only and limited. Use your own for production.

**Q: Can I use local models?**  
A: Yes, but requires GPU. The API is easier and faster.

**Q: How much does it cost?**  
A: Free-tier is free. Paid plans start at $9/month.

**Q: Can I use other models?**  
A: Yes, change `self.model_name` in `backend/model_summary.py`.

**Q: What if the API is down?**  
A: You'll get an error. Check https://status.huggingface.co/

## Next Steps

1. ✅ Install dependencies: `pip install -r requirements.txt`
2. ✅ Start backend: `uvicorn backend.main:app --reload`
3. ✅ Launch UI: `python ui/main.py`
4. ✅ Run simulation
5. ✅ Generate summary (uses HF API)
6. ✅ Export to PDF

Enjoy using Quantum Ledger v2 with Hugging Face AI summaries!

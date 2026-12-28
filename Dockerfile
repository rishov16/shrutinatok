# Shruti Natok's API, for Hugging Face Spaces (Docker) or any container host.
#   docker build -t shrutinatok . && docker run -p 7860:7860 --env-file .env shrutinatok
# Secrets (Space settings → Variables and secrets): SARVAM_API_KEY, GEMINI_API_KEY.
# Optional: ALLOWED_ORIGINS (the Vercel site's URL), PUBLIC_VISITOR_RS, PUBLIC_DAILY_RS.
FROM python:3.12-slim

# ffmpeg for audio; Node.js for Remotion, the editor; the libraries Remotion's headless browser needs
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl ca-certificates gnupg \
      libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 \
      libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2 libpango-1.0-0 libcairo2 fonts-noto-core \
 && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && apt-get install -y nodejs \
 && rm -rf /var/lib/apt/lists/*

# Hugging Face runs containers as user 1000
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=user . .
USER user
# the synthesized music, stings and sounds (not kept in git), then Remotion and its browser
RUN python tools/make_sounds.py && cd video && npm ci --no-audit --no-fund && npx remotion browser ensure

ENV SHRUTI_DATA=/home/user/app/out/web PYTHONUNBUFFERED=1
EXPOSE 7860
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "7860"]

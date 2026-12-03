<div align="center">
  <a href="https://github.com/ShraddhaParmar09">
    <img src="assets/banners/profile-banner.svg" alt="Shraddha Parmar — AI / ML Engineer" width="100%" />
  </a>

  <p>
    <a href="#about-me">About Me</a> ·
    <a href="#tech-stack">Tech Stack</a> ·
    <a href="#featured-projects">Featured Projects</a> ·
    <a href="#github-statistics">GitHub Statistics</a> ·
    <a href="#currently-exploring">Currently Exploring</a> ·
    <a href="#lets-connect">Let's Connect</a>
  </p>

  <img src="assets/illustrations/hero-terminal.svg" alt="Terminal-style introduction for Shraddha Parmar, AI and ML Engineer" width="100%" />
</div>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

## About Me

<table width="100%">
  <tr>
    <td width="68%" valign="top">
      <p>
        I am <strong>Shraddha Parmar</strong>, an <strong>AI / ML Engineer</strong> from Ahmedabad, Gujarat working across <strong>Computer Vision</strong>, <strong>Generative AI</strong>, and <strong>Edge AI</strong> deployment — building practical models and taking them from training to real-world systems.
      </p>
      <p>
        My work spans neural network optimization for embedded hardware, real-time vision and voice pipelines, and grounded retrieval systems backed by deterministic evaluation.
      </p>
    </td>
    <td width="32%" align="center" valign="middle">
      <img src="assets/illustrations/orbital-decoration.svg" alt="Geometric ring illustration" width="210" />
    </td>
  </tr>
</table>

### Currently Working

<div align="center">
  <img src="assets/illustrations/currently-working.svg" alt="Currently Working dashboard showing active repositories OSV5M Location Image Classifier and DocuMind AI, and AI/ML interests" width="100%" />
</div>

### Experience

- **AI/ML Research Intern — Convasys Technologies** *(February – May 2026)*
  - Contributed to the **LOFT AI** smart-home platform across voice assistant, conversational AI, and sensor automation workflows.
  - Implemented real-time CCTV detection using **YOLO**, language model pipelines with **Llama** and **Qwen**, and multilingual translation using **NLLB**.
  - Deployed edge AI workloads on **NVIDIA RTX** GPUs and **Hailo** accelerators, backed by **MQTT** messaging and **PostgreSQL** / **SQLite** storage.
  - Demonstrated the live system at **Smart Home Expo 2026** in Mumbai.
- **AI/ML Research Trainee — ISRO — Space Applications Centre** *(January – April 2025)*
  - Contributed to AI/ML research for Gaganyaan voice interaction systems.
  - Built real-time voice command recognition models using **Python** and **TensorFlow**, deployed on **NVIDIA Jetson** hardware with quantization and pruning optimization.
- **Python Django Intern — InfoLabz** *(June – July 2024)*
  - Developed backend web features using **Python**, **Django**, **Django ORM**, **SQLite**, and **REST APIs**.

### Education

- **B.E. in Computer Engineering** — L.D. College of Engineering *(2022–2025)* · CGPA: **8.51**
- **Diploma in Computer Engineering** — Government Polytechnic for Girls, Surat *(2019–2022)* · CGPA: **9.71**

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

## Tech Stack

<div align="center">
  <img src="assets/illustrations/tech-stack-map.svg" alt="Connected technology map grouping ML and Computer Vision, LLMs and RAG, Edge AI and Hardware, and APIs, Data, and MLOps" width="100%" />
</div>

<details>
  <summary>View technologies by category</summary>
  <ul>
    <li><strong>ML &amp; Computer Vision:</strong> Python, PyTorch, TensorFlow, scikit-learn, YOLO, ResNet18, NumPy, Pandas, Speech / ASR</li>
    <li><strong>LLMs, RAG &amp; Generative AI:</strong> RAG, Llama, Qwen, Ollama, NLLB, Hugging Face, ChromaDB, Sentence Transformers, AI Agents <em>(Learning)</em></li>
    <li><strong>Edge AI &amp; Hardware:</strong> NVIDIA Jetson Orin, NVIDIA RTX GPUs, Hailo Accelerators, MQTT / IoT, Quantization, Model Pruning</li>
    <li><strong>APIs, Data &amp; MLOps:</strong> FastAPI, Streamlit, Django, REST APIs, PostgreSQL, SQLite, Docker, Git &amp; GitHub, Linux</li>
  </ul>
</details>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

## Featured Projects

<table width="100%">
  <tr>
    <td valign="top">
      <h3>
        <code>01</code> · <a href="https://github.com/ShraddhaParmar09/location-image-classifier-mlops">Location Image Classifier — OSV5M</a>
      </h3>
      <p>
        End-to-end geographical image classification system built on the OSV5M dataset using a fine-tuned <strong>ResNet18</strong> backbone in <strong>PyTorch</strong> and served through a structured <strong>FastAPI</strong> inference service.
      </p>
      <ul>
        <li><strong>Model &amp; Task:</strong> Transfer learning pipeline with custom CNN experimentation and fine-tuned <strong>ResNet18</strong> for geolocation image classification.</li>
        <li><strong>Validation Result:</strong> Achieved <strong>81.73%</strong> pilot validation accuracy.</li>
        <li><strong>Deployment:</strong> Packaged with <strong>FastAPI</strong> for reproducible inference serving and MLOps workflows.</li>
      </ul>
      <p>
        <code>Python</code> · <code>PyTorch</code> · <code>ResNet18</code> · <code>FastAPI</code> · <code>Computer Vision</code> · <code>MLOps</code>
      </p>
      <p>
        <a href="https://github.com/ShraddhaParmar09/location-image-classifier-mlops"><strong>Explore Repository →</strong></a>
      </p>
    </td>
  </tr>
</table>

<table width="100%">
  <tr>
    <td valign="top">
      <h3>
        <code>02</code> · <a href="https://github.com/ShraddhaParmar09/DocuMind-AI">DocuMind AI — Grounded RAG System</a>
      </h3>
      <p>
        Local document question-answering application for TXT and PDF files designed around <strong>fail-closed evidence verification</strong> so answers stay strictly grounded in retrieved context.
      </p>
      <ul>
        <li><strong>Retrieval Pipeline:</strong> Page-aware chunking, <code>all-MiniLM-L6-v2</code> embeddings, similarity thresholding, and source-diverse retrieval in <strong>ChromaDB</strong>.</li>
        <li><strong>Verification:</strong> Local <strong>Ollama</strong> (<code>qwen2.5:3b</code>) generation paired with deterministic quote-to-chunk matching and independent claim entailment checks.</li>
        <li><strong>Testing &amp; Evaluation:</strong> Backed by 69 unit/regression tests and an isolated answer and retrieval evaluation suite.</li>
      </ul>
      <p>
        <code>Python</code> · <code>RAG</code> · <code>ChromaDB</code> · <code>Ollama</code> · <code>Sentence Transformers</code> · <code>Streamlit</code>
      </p>
      <p>
        <a href="https://github.com/ShraddhaParmar09/DocuMind-AI"><strong>Explore Repository →</strong></a>
      </p>
    </td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

## GitHub Statistics

<p align="center">
  <a href="https://github.com/ShraddhaParmar09">
    <img src="https://github-profile-summary-cards.vercel.app/api/cards/stats?username=ShraddhaParmar09&theme=tokyonight" alt="GitHub Statistics for ShraddhaParmar09" width="340" />
  </a>
  <a href="https://github.com/ShraddhaParmar09">
    <img src="https://streak-stats.demolab.com?user=ShraddhaParmar09&hide_border=false&background=0B1430&border=1E2D5A&ring=8B5CF6&fire=F0ABFC&currStreakNum=F7FBFF&sideNums=F7FBFF&currStreakLabel=38BDF8&sideLabels=8B5CF6&dates=94A3B8" alt="GitHub Contribution Streak for ShraddhaParmar09" width="465" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/ShraddhaParmar09">
    <img src="https://github-profile-summary-cards.vercel.app/api/cards/profile-details?username=ShraddhaParmar09&theme=tokyonight" alt="Contribution activity graph and GitHub profile details for ShraddhaParmar09" width="820" />
  </a>
</p>

<p align="center">
  <sub>
    Live statistics rely on external rendering services. Direct GitHub links remain available below if any card is unavailable:<br />
    <a href="https://github.com/ShraddhaParmar09">GitHub Profile</a> ·
    <a href="https://github.com/ShraddhaParmar09?tab=repositories">Public Repositories</a> ·
    <a href="https://github.com/ShraddhaParmar09/location-image-classifier-mlops">OSV5M Location Classifier</a> ·
    <a href="https://github.com/ShraddhaParmar09/DocuMind-AI">DocuMind AI</a>
  </sub>
</p>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

## Currently Exploring

<div align="center">
  <img src="assets/illustrations/constellation-decoration.svg" alt="Connected node illustration" width="260" />
</div>

<table width="100%">
  <tr>
    <td width="30%" valign="top"><strong>Retrieval-Augmented Generation (RAG)</strong></td>
    <td valign="top">Exploring hybrid BM25 + dense retrieval, cross-encoder reranking, chunking trade-offs, and deterministic evidence verification.</td>
  </tr>
  <tr>
    <td valign="top"><strong>Large Language Models (LLMs)</strong></td>
    <td valign="top">Experimenting with local inference workflows, structured output validation, and reducing unsupported model claims.</td>
  </tr>
  <tr>
    <td valign="top"><strong>AI Agents</strong></td>
    <td valign="top">Learning tool-calling agent patterns, multi-step task execution, and grounded verification loops.</td>
  </tr>
  <tr>
    <td valign="top"><strong>Applied Vision &amp; Edge AI</strong></td>
    <td valign="top">Refining practical model optimization, quantization, and FastAPI / accelerator deployment workflows.</td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

## Let's Connect

<div align="center">
  <p>
    Open to AI/ML engineering roles, research collaborations, and practical intelligent-systems projects.
  </p>
  <p>
    <a href="https://github.com/ShraddhaParmar09">
      <img src="assets/illustrations/link-github.svg" alt="GitHub: ShraddhaParmar09" width="210" />
    </a>
    &nbsp;
    <a href="https://www.linkedin.com/in/shraddha-parmar-93cc96243/">
      <img src="assets/illustrations/link-linkedin.svg" alt="LinkedIn: Shraddha Parmar" width="210" />
    </a>
    &nbsp;
    <a href="mailto:shraddhaparmar2709@gmail.com">
      <img src="assets/illustrations/link-email.svg" alt="Email: shraddhaparmar2709@gmail.com" width="262" />
    </a>
  </p>
  <p>
    <sub>
      <a href="https://github.com/ShraddhaParmar09">GitHub</a> ·
      <a href="https://www.linkedin.com/in/shraddha-parmar-93cc96243/">LinkedIn</a> ·
      <a href="mailto:shraddhaparmar2709@gmail.com">shraddhaparmar2709@gmail.com</a>
    </sub>
  </p>
</div>

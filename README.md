<div align="center">
  <a href="https://github.com/ShraddhaParmar09">
    <img src="assets/banners/profile-banner.svg" alt="Shraddha Parmar — AI / ML Engineer" width="100%" />
  </a>

  <p>
    <a href="#about-me">About</a> &nbsp;·&nbsp;
    <a href="#skills-network">Skills Network</a> &nbsp;·&nbsp;
    <a href="#featured-projects">Projects</a> &nbsp;·&nbsp;
    <a href="#experience">Experience</a> &nbsp;·&nbsp;
    <a href="#github-statistics">Contributions</a> &nbsp;·&nbsp;
    <a href="#currently-exploring">Exploring</a> &nbsp;·&nbsp;
    <a href="#lets-connect">Connect</a>
  </p>

  <img src="assets/illustrations/editorial-title.svg" alt="" width="380" />
</div>

<table width="100%">
  <tr>
    <td width="64%" valign="middle">
      <h3><em>Building intelligent things, one experiment at a time.</em></h3>
      <p>
        <strong>Shraddha Parmar</strong> — <strong>AI / ML Engineer</strong><br />
        <code>Computer Vision</code> &nbsp;·&nbsp; <code>Machine Learning</code> &nbsp;·&nbsp; <code>Generative AI</code>
      </p>
      <p>
        I build practical AI systems from experimentation to deployment — spanning computer vision models, edge-optimized speech and sensor pipelines, and grounded retrieval workflows.
      </p>
    </td>
    <td width="36%" align="center" valign="middle">
      <img src="assets/illustrations/orbital-decoration.svg" alt="Minimalist orbital artwork in midnight navy, violet, blue, and soft pink" width="220" />
    </td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="about-me"></a>
## About Me

<table width="100%">
  <tr>
    <td width="60%" valign="top">
      <p>
        Grounded in <strong>Computer Engineering</strong> and driven by curiosity, I focus on turning machine learning ideas into dependable, measurable software systems.
      </p>
      <p>
        My work brings together hands-on experimentation, careful evaluation, and creative problem-solving — from fine-tuning vision models and optimizing neural networks for embedded hardware to designing fail-closed retrieval pipelines.
      </p>
    </td>
    <td width="40%" valign="top">
      <p><strong>Education</strong></p>
      <ul>
        <li>
          <strong>B.E. Computer Engineering</strong><br />
          L.D. College of Engineering · <em>2022–2025</em><br />
          CGPA: <strong>8.51</strong>
        </li>
        <li>
          <strong>Diploma in Computer Engineering</strong><br />
          Government Polytechnic for Girls, Surat · <em>2019–2022</em><br />
          Score: <strong>9.71</strong>
        </li>
      </ul>
    </td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="skills-network"></a>
## Connected Technology Skills Network

<p>
  <em>Central focus: <strong>AI / ML</strong> — distinguishing technologies applied in production and published work from active hands-on learning and current exploration.</em>
</p>

<div align="center">
  <img src="assets/illustrations/skills-network.svg" alt="Connected Technology Skills Network centered on AI / ML, distinguishing Applied Experience, Hands-on Learning, Currently Exploring, and Git under Development Tools" width="100%" />
</div>

<p align="center">
  <sub>
    <strong>Development Tools:</strong> <code>Git</code> &nbsp;·&nbsp; Version Control &nbsp;|&nbsp;
    <strong>Key:</strong> Solid = Applied Experience · Dual-tone Ring = Hands-on Learning · Dashed = Currently Exploring
  </sub>
</p>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="featured-projects"></a>
## Featured Projects

<table width="100%">
  <tr>
    <td width="54%" valign="top">
      <p><code>PROJECT 01</code> &nbsp;·&nbsp; <sub>OSV5M · Computer Vision</sub></p>
      <h4>
        <a href="https://github.com/ShraddhaParmar09/location-image-classifier-mlops">Location Image Classifier (OSV5M)</a>
      </h4>
      <p>
        Country-level geographical image classification on a balanced 1,000-image, 10-country pilot subset of OSV5M, using sequence-aware splitting (803 train / 197 validation) to prevent location leakage.
      </p>
      <ul>
        <li>Fine-tuned a <strong>ResNet18</strong> backbone in <strong>PyTorch</strong>, reaching <strong>81.73%</strong> pilot validation accuracy (<code>0.7980</code> macro F1).</li>
        <li>Packaged inference behind a <strong>FastAPI</strong> service (<code>GET /health</code>, <code>POST /predict</code> returning top-3 predictions) with automated API tests.</li>
      </ul>
      <p>
        <code>Python</code> · <code>PyTorch</code> · <code>ResNet18</code> · <code>FastAPI</code>
        &nbsp;—&nbsp;
        <a href="https://github.com/ShraddhaParmar09/location-image-classifier-mlops"><strong>View Repository →</strong></a>
      </p>
    </td>
    <td width="46%" align="center" valign="middle">
      <img src="assets/illustrations/project-osv5m.svg" alt="OSV5M Location Image Classifier visual architecture showing stylized geolocation map, street-view input, ResNet18 residual skip connections, and FastAPI top-3 inference" width="100%" />
      <p><sub><strong>81.73%</strong> pilot validation accuracy · <code>0.7980</code> macro F1</sub></p>
    </td>
  </tr>
</table>

<table width="100%">
  <tr>
    <td width="54%" valign="top">
      <p><code>PROJECT 02</code> &nbsp;·&nbsp; <sub>DocuMind AI · Grounded RAG System</sub></p>
      <h4>
        <a href="https://github.com/ShraddhaParmar09/DocuMind-AI">DocuMind AI — Grounded RAG System</a>
      </h4>
      <p>
        Local document question-answering system for <code>.txt</code> and <code>.pdf</code> files built around <strong>fail-closed evidence verification</strong> so answers stay strictly traceable to retrieved context.
      </p>
      <ul>
        <li>Combines page-aware chunking, <code>all-MiniLM-L6-v2</code> embeddings, similarity-filtered ChromaDB retrieval, and local <strong>Ollama</strong> (<code>qwen2.5:3b</code>) inference.</li>
        <li>Enforces deterministic quote-to-chunk matching and independent claim entailment verification; isolated evaluations achieved <code>100%</code> (8/8) on answerable queries, <code>100%</code> (8/8) safe refusal on unanswerable queries, and <code>1.000</code> Precision@3 / Recall@3 / MRR.</li>
      </ul>
      <p>
        <code>Python</code> · <code>Retrieval-Augmented Generation</code> · <code>Embeddings</code> · <code>Ollama</code>
        &nbsp;—&nbsp;
        <a href="https://github.com/ShraddhaParmar09/DocuMind-AI"><strong>View Repository →</strong></a>
      </p>
    </td>
    <td width="46%" align="center" valign="middle">
      <img src="assets/illustrations/project-documind.svg" alt="DocuMind AI grounded RAG pipeline showing TXT and PDF ingestion, page-aware chunking, all-MiniLM-L6-v2 embeddings and ChromaDB cosine retrieval, and Ollama qwen2.5:3b verification" width="100%" />
      <p><sub><strong>100%</strong> safe refusal on unanswerable evals · <code>1.000</code> Precision@3 / Recall@3 / MRR</sub></p>
    </td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="experience"></a>
## Internship &amp; Research Experience

<table width="100%">
  <tr>
    <td width="54%" valign="top">
      <p><code>FEATURED INTERNSHIP</code> &nbsp;·&nbsp; <sub>February – May 2026</sub></p>
      <h4>LOFT Smart-Home AI Platform</h4>
      <p><strong>Convasys Technologies</strong> · AI/ML Research Intern</p>
      <p>
        Contributed to applied AI pipelines across voice interaction, conversational assistance, and sensor-driven smart-home automation, demonstrated live at <strong>Smart Home Expo 2026</strong> in Mumbai.
      </p>
      <ul>
        <li>Implemented real-time CCTV detection using <strong>YOLO</strong>, conversational workflows with <strong>Llama</strong> and <strong>Qwen</strong>, and multilingual translation using <strong>NLLB</strong>.</li>
        <li>Deployed edge AI workloads on <strong>NVIDIA RTX</strong> GPUs and <strong>Hailo</strong> accelerators, backed by <strong>MQTT</strong> messaging and <strong>PostgreSQL</strong> / <strong>SQLite</strong> storage.</li>
      </ul>
      <p>
        <code>YOLO</code> · <code>Llama</code> · <code>Qwen</code> · <code>MQTT</code> · <code>PostgreSQL</code> · <code>SQLite</code>
      </p>
    </td>
    <td width="46%" align="center" valign="middle">
      <img src="assets/illustrations/project-loft.svg" alt="LOFT Smart-Home AI architecture showing connected Voice Assistant, CCTV Detection, and Sensor Automation modules for Convasys Technologies" width="100%" />
      <p><sub>Demonstrated live at <strong>Smart Home Expo 2026</strong>, Mumbai</sub></p>
    </td>
  </tr>
</table>

<table width="100%">
  <tr>
    <td width="54%" valign="top">
      <p><code>RESEARCH INTERNSHIP</code> &nbsp;·&nbsp; <sub>January – April 2025</sub></p>
      <h4>Gaganyaan Voice Interaction AI Research</h4>
      <p><strong>ISRO — Space Applications Centre</strong> · AI/ML Research Trainee</p>
      <p>
        Contributed to AI/ML research for Gaganyaan voice interaction systems, building real-time voice command recognition models in <strong>Python</strong> and <strong>TensorFlow</strong> optimized via quantization and pruning for <strong>NVIDIA Jetson</strong> hardware.
      </p>
      <p>
        <code>Python</code> · <code>TensorFlow</code> · <code>NVIDIA Jetson</code> · <code>Quantization</code> · <code>Pruning</code>
      </p>
    </td>
    <td width="46%" align="center" valign="middle">
      <img src="assets/illustrations/project-isro.svg" alt="Gaganyaan Voice AI research pipeline showing noisy speech processing, TensorFlow recognition model optimization, and NVIDIA Jetson edge platform" width="100%" />
      <p><sub>Edge speech recognition research · Space Applications Centre</sub></p>
    </td>
  </tr>
</table>

<table width="100%">
  <tr>
    <td width="28%" valign="top">
      <p><strong>InfoLabz</strong><br />Python Django Intern<br /><em>June – July 2024</em></p>
    </td>
    <td width="72%" valign="top">
      <p>
        Developed backend web features and <strong>REST APIs</strong> using <strong>Python</strong>, <strong>Django</strong>, <strong>Django ORM</strong>, and <strong>SQLite</strong>.
      </p>
    </td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="github-statistics"></a>
## GitHub Statistics

<div align="center">
  <a href="https://github.com/ShraddhaParmar09">
    <img src="assets/illustrations/contribution-art.svg" alt="GitHub contribution activity calendar for ShraddhaParmar09" width="100%" />
  </a>
  <p>
    <a href="https://github.com/ShraddhaParmar09"><strong>GitHub Profile</strong></a> &nbsp;·&nbsp;
    <a href="https://github.com/ShraddhaParmar09?tab=repositories"><strong>Repositories</strong></a> &nbsp;·&nbsp;
    <a href="https://github.com/ShraddhaParmar09/location-image-classifier-mlops"><strong>OSV5M Classifier</strong></a> &nbsp;·&nbsp;
    <a href="https://github.com/ShraddhaParmar09/DocuMind-AI"><strong>DocuMind AI</strong></a>
  </p>
</div>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="currently-exploring"></a>
## Currently Exploring

<table width="100%">
  <tr>
    <td width="34%" align="center" valign="middle">
      <img src="assets/illustrations/constellation-decoration.svg" alt="Connected star-node illustration in violet, sky blue, and soft pink" width="240" />
    </td>
    <td width="66%" valign="top">
      <p><sub><em>Ongoing learning and experimentation — separate from applied internship and production work.</em></sub></p>
      <ul>
        <li><strong>Retrieval-Augmented Generation</strong> — Exploring hybrid retrieval, reranking trade-offs, and grounded verification.</li>
        <li><strong>Large Language Models</strong> — Experimenting with local inference, structured output validation, and reducing unsupported claims.</li>
        <li><strong>AI Agents</strong> — Learning tool-calling patterns, multi-step execution, and verification loops.</li>
        <li><strong>Agentic Workflows</strong> — Designing reliable multi-step pipelines with clear guardrails and evaluation checkpoints.</li>
        <li><strong>Applied Vision &amp; Practical AI Systems</strong> — Refining model optimization, quantization, and clean deployment workflows.</li>
      </ul>
    </td>
  </tr>
</table>

<img src="assets/dividers/section-divider.svg" alt="" width="100%" />

<a id="lets-connect"></a>
## Let's Connect

<div align="center">
  <p>
    Open to AI / ML engineering roles, applied research collaborations, and thoughtful intelligent-systems work.
  </p>
  <p>
    <a href="https://github.com/ShraddhaParmar09">
      <img src="assets/illustrations/link-github.svg" alt="GitHub: ShraddhaParmar09" width="210" />
    </a>
    &nbsp;
    <a href="https://www.linkedin.com/in/shraddhaa-parmar/">
      <img src="assets/illustrations/link-linkedin.svg" alt="LinkedIn: Shraddha Parmar" width="210" />
    </a>
    &nbsp;
    <a href="mailto:shraddhaparmar2709@gmail.com">
      <img src="assets/illustrations/link-email.svg" alt="Email: shraddhaparmar2709@gmail.com" width="262" />
    </a>
  </p>
  <p>
    <sub>
      <a href="https://github.com/ShraddhaParmar09">GitHub</a> &nbsp;·&nbsp;
      <a href="https://www.linkedin.com/in/shraddhaa-parmar/">LinkedIn</a> &nbsp;·&nbsp;
      <a href="mailto:shraddhaparmar2709@gmail.com">shraddhaparmar2709@gmail.com</a>
    </sub>
  </p>
</div>

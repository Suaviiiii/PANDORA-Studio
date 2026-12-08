// PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
// SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
/* ============================================================================
   PANDORA Hub — definição dos sites + controles específicos por site
   Cada `controls` vira botões no popup e no painel da página, e antes de enviar
   o prompt a extensão seleciona cada opção na tela do site (abrindo o menu de
   configurações se ela estiver lá dentro).
   ============================================================================ */

var AS_SITES = [
  {
    id: "flow",
    name: "Google Flow",
    hosts: ["flow.google.com", "labs.google"],
    home: "https://flow.google.com/",
    mode: "media",
    useDebugger: true,
    keepProjectUrl: true,
    settingsTriggers: [
      "gatilho de configurações",
      "configurações",
      "settings",
      "tune",
      "opções",
      "options"
    ],
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "image",
        options: [
          {
            value: "image",
            label: "Imagem",
            mode: "media",
            match: ["imagem", "image", "criar imagem", "create image", "text to image", "frames", "quadro"]
          },
          {
            value: "video",
            label: "Vídeo",
            mode: "media",
            match: ["vídeo", "video", "criar vídeo", "create video", "text to video", "texto para vídeo"]
          }
        ]
      },
      {
        key: "count",
        label: "Qtd",
        type: "pills",
        default: "1",
        options: [
          { value: "1", label: "1", match: ["1", "1x", "x1", "1 saída", "1 output", "1 imagem", "1 vídeo"] },
          { value: "2", label: "2", match: ["2", "2x", "x2", "2 saídas", "2 outputs", "2 imagens", "2 vídeos"] },
          { value: "3", label: "3", match: ["3", "3x", "x3", "3 saídas", "3 outputs", "3 imagens", "3 vídeos"] },
          { value: "4", label: "4", match: ["4", "4x", "x4", "4 saídas", "4 outputs", "4 imagens", "4 vídeos"] }
        ]
      },
      {
        key: "aspect",
        label: "Proporção",
        type: "pills",
        default: "16:9",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "16:9", label: "16:9", match: ["16:9", "paisagem", "landscape", "horizontal", "widescreen"] },
          { value: "9:16", label: "9:16", match: ["9:16", "retrato", "portrait", "vertical"] },
          { value: "1:1", label: "1:1", match: ["1:1", "quadrado", "square"] }
        ]
      },
      {
        key: "resolution",
        label: "Resolução",
        type: "pills",
        default: "",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "720p", label: "720p", match: ["720p", "720", "hd", "padrão", "standard"] },
          { value: "1080p", label: "1080p", match: ["1080p", "1080", "full hd", "fhd", "alta", "high"] },
          { value: "4k", label: "4K", match: ["4k", "2160p", "ultra"] }
        ]
      },
      {
        key: "model",
        label: "Modelo",
        type: "select",
        default: "",
        allowCustom: true,
        options: [
          { value: "", label: "Padrão do site", match: [] },
          { value: "Nano Banana", label: "Nano Banana (imagem)", match: ["nano banana", "imagen"] },
          { value: "Imagen 4", label: "Imagen 4", match: ["imagen 4", "imagen4"] },
          { value: "Veo 3.1 - Fast", label: "Veo 3.1 Fast (vídeo)", match: ["veo 3.1 - fast", "veo 3.1 fast", "veo fast", "fast"] },
          { value: "Veo 3.1 - Quality", label: "Veo 3.1 Quality (vídeo)", match: ["veo 3.1 - quality", "veo 3.1 quality", "veo quality", "quality"] },
          { value: "Veo 2", label: "Veo 2", match: ["veo 2", "veo2"] }
        ]
      }
    ],
    input: ["div[contenteditable='true']", "[role='textbox']"],
    send: [
      "button[aria-label*='Iniciar geração' i]",
      "button[aria-label*='Gerar' i]",
      "button[aria-label*='Generate' i]"
    ],
    busy: [
      "button[aria-label*='Cancelar' i]",
      "button[aria-label*='Cancel' i]",
      "[role='progressbar']"
    ],
    result: ["video", "img"]
  },
  {
    id: "dreamina",
    name: "Seedance / Dreamina",
    hosts: ["dreamina.capcut.com"],
    home: "https://dreamina.capcut.com/",
    mode: "media",
    useDebugger: true,
    keepProjectUrl: true,
    settingsTriggers: ["settings", "configurações", "aspect", "ratio", "resolution", "model"],
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "video",
        options: [
          { value: "video", label: "Vídeo (Seedance)", mode: "media", match: ["video", "vídeo", "seedance", "video generation", "ai video"] },
          { value: "image", label: "Imagem (Seedream)", mode: "media", match: ["image", "imagem", "seedream", "image generation", "ai image"] }
        ]
      },
      {
        key: "count",
        label: "Qtd",
        type: "pills",
        default: "1",
        options: [
          { value: "1", label: "1", match: ["1", "1x", "x1"] },
          { value: "2", label: "2", match: ["2", "2x", "x2"] },
          { value: "3", label: "3", match: ["3", "3x", "x3"] },
          { value: "4", label: "4", match: ["4", "4x", "x4"] }
        ]
      },
      {
        key: "aspect",
        label: "Proporção",
        type: "pills",
        default: "16:9",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "16:9", label: "16:9", match: ["16:9"] },
          { value: "9:16", label: "9:16", match: ["9:16"] },
          { value: "1:1", label: "1:1", match: ["1:1"] },
          { value: "4:3", label: "4:3", match: ["4:3"] },
          { value: "3:4", label: "3:4", match: ["3:4"] },
          { value: "21:9", label: "21:9", match: ["21:9"] }
        ]
      },
      {
        key: "resolution",
        label: "Resolução",
        type: "pills",
        default: "",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "720p", label: "720p", match: ["720p", "720", "1k", "standard"] },
          { value: "1080p", label: "1080p", match: ["1080p", "1080", "2k", "high", "hd"] },
          { value: "4k", label: "4K", match: ["4k", "ultra"] }
        ]
      },
      {
        key: "duration",
        label: "Duração",
        type: "pills",
        default: "",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "5s", label: "5s", match: ["5s", "5 s", "5 sec", "5 segundos"] },
          { value: "10s", label: "10s", match: ["10s", "10 s", "10 sec", "10 segundos"] }
        ]
      },
      {
        key: "model",
        label: "Modelo",
        type: "select",
        default: "",
        allowCustom: true,
        options: [
          { value: "", label: "Padrão do site", match: [] },
          { value: "Seedance 1.0 Pro", label: "Seedance 1.0 Pro", match: ["seedance 1.0 pro", "seedance pro", "1.0 pro"] },
          { value: "Seedance 1.0 Lite", label: "Seedance 1.0 Lite", match: ["seedance 1.0 lite", "seedance lite", "1.0 lite"] },
          { value: "Seedream 3.0", label: "Seedream 3.0", match: ["seedream 3.0", "seedream 3", "3.0"] },
          { value: "Seedream 4.0", label: "Seedream 4.0", match: ["seedream 4.0", "seedream 4", "4.0"] }
        ]
      }
    ],
    input: ["textarea", "div[contenteditable='true']"],
    send: [
      "button[aria-label*='Gerar' i]",
      "button[aria-label*='Generate' i]",
      "button[type='submit']"
    ],
    busy: ["[role='progressbar']", "button[aria-label*='Cancel' i]"],
    result: ["video", "img"]
  },
  {
    id: "meta",
    name: "Meta AI",
    hosts: ["meta.ai"],
    home: "https://www.meta.ai/",
    mode: "media",
    useDebugger: true,
    settingsTriggers: ["proporção", "aspect", "orientation", "opções", "settings", "style", "estilo"],
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "image",
        options: [
          { value: "image", label: "Imagem", mode: "media", prefix: "Imagine ", match: ["imagine", "imagem", "image", "criar imagem", "create image"] },
          { value: "video", label: "Animar / Vídeo", mode: "media", match: ["animate", "animar", "vídeo", "video"] },
          { value: "text", label: "Chat (texto)", mode: "text", match: [] }
        ]
      },
      {
        key: "count",
        label: "Qtd",
        type: "pills",
        default: "4",
        options: [
          { value: "1", label: "1", match: ["1", "1x"] },
          { value: "2", label: "2", match: ["2", "2x"] },
          { value: "3", label: "3", match: ["3", "3x"] },
          { value: "4", label: "4", match: ["4", "4x"] }
        ]
      },
      {
        key: "aspect",
        label: "Proporção",
        type: "pills",
        default: "16:9",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "16:9", label: "16:9", match: ["16:9", "landscape", "paisagem", "horizontal"] },
          { value: "9:16", label: "9:16", match: ["9:16", "portrait", "retrato", "vertical"] },
          { value: "1:1", label: "1:1", match: ["1:1", "square", "quadrado"] }
        ]
      }
    ],
    input: ["textarea", "div[contenteditable='true'][role='textbox']", "div[contenteditable='true']"],
    send: [
      "div[role='button'][aria-label*='Enviar' i]",
      "button[aria-label*='Enviar' i]",
      "div[role='button'][aria-label*='Send' i]",
      "button[aria-label*='Send' i]",
      "button[aria-label*='Generate' i]",
      "button[aria-label*='Imagine' i]"
    ],
    busy: ["div[role='button'][aria-label*='Parar' i]", "button[aria-label*='Parar' i]", "button[aria-label*='Stop' i]"],
    result: ["div[data-testid*='assistant']", "div.markdown", "article"]
  },
  {
    id: "chatgpt",
    name: "ChatGPT",
    hosts: ["chatgpt.com"],
    home: "https://chatgpt.com/",
    mode: "text",
    useDebugger: false,
    settingsTriggers: [],
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "text",
        options: [
          { value: "text", label: "Texto", mode: "text", match: [] },
          { value: "image", label: "Imagem", mode: "media", prefix: "Create an image: ", match: ["create image", "criar imagem", "image", "imagem"] }
        ]
      },
      {
        key: "aspect",
        label: "Proporção (img)",
        type: "pills",
        default: "",
        options: [
          { value: "", label: "Auto", match: [] },
          { value: "16:9", label: "16:9", promptSuffix: " -- wide 16:9 landscape aspect ratio", match: ["16:9", "landscape"] },
          { value: "9:16", label: "9:16", promptSuffix: " -- vertical 9:16 portrait aspect ratio", match: ["9:16", "portrait"] },
          { value: "1:1", label: "1:1", promptSuffix: " -- square 1:1 aspect ratio", match: ["1:1", "square"] }
        ]
      },
      {
        key: "count",
        label: "Qtd",
        type: "pills",
        default: "",  // o site não tem seletor de quantidade confirmado
        options: [
          { value: "", label: "Site", match: [] },
          { value: "1", label: "1", match: ["1"] },
          { value: "2", label: "2", match: ["2"] },
          { value: "3", label: "3", match: ["3"] },
          { value: "4", label: "4", match: ["4"] }
        ]
      }
    ],
    input: [
      "#prompt-textarea",
      "textarea#prompt-textarea",
      "form div[contenteditable='true']",
      "main textarea"
    ],
    send: [
      "[data-testid='send-button']",
      "button[data-testid='fruitjuice-send-button']",
      "button[aria-label*='Send' i]",
      "button[aria-label*='Enviar' i]"
    ],
    busy: [
      "[data-testid='stop-button']",
      "button[aria-label*='Stop' i]",
      "button[aria-label*='Parar' i]"
    ],
    result: ["[data-message-author-role='assistant']"]
  },
  {
    id: "gemini",
    name: "Gemini",
    hosts: ["gemini.google.com"],
    home: "https://gemini.google.com/app",
    mode: "text",
    useDebugger: false,
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "text",
        options: [
          { value: "text", label: "Texto", mode: "text", match: [] },
          { value: "image", label: "Imagem", mode: "media", prefix: "Gere uma imagem: ", match: ["imagem", "image", "imagen"] },
          { value: "video", label: "Vídeo (Veo)", mode: "media", match: ["vídeo", "video", "veo"] }
        ]
      },
      {
        key: "aspect",
        label: "Proporção",
        type: "pills",
        default: "",
        options: [
          { value: "", label: "Auto", match: [] },
          { value: "16:9", label: "16:9", promptSuffix: " (proporção 16:9 paisagem)", match: ["16:9", "paisagem", "landscape"] },
          { value: "9:16", label: "9:16", promptSuffix: " (proporção 9:16 retrato)", match: ["9:16", "retrato", "portrait"] },
          { value: "1:1", label: "1:1", promptSuffix: " (proporção 1:1 quadrado)", match: ["1:1", "quadrado", "square"] }
        ]
      }
    ],
    input: [
      "rich-textarea .ql-editor",
      "div.ql-editor[contenteditable='true']",
      "main textarea"
    ],
    send: [
      "button[aria-label*='Enviar' i]",
      "button[aria-label*='Send' i]",
      "button.send-button"
    ],
    busy: [
      "button[aria-label*='Parar' i]",
      "button[aria-label*='Stop' i]",
      "mat-progress-spinner"
    ],
    result: ["model-response", "message-content", ".model-response-text"]
  },
  {
    id: "grok",
    name: "Grok",
    hosts: ["grok.com"],
    home: "https://grok.com/",
    mode: "text",
    useDebugger: false,
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "text",
        options: [
          { value: "text", label: "Texto", mode: "text", match: ["chat", "ask"] },
          { value: "image", label: "Imagem", mode: "media", prefix: "Generate an image: ", match: ["image", "imagem", "create image", "Aurora"] }
        ]
      },
      {
        key: "count",
        label: "Qtd",
        type: "pills",
        default: "",  // o site não tem seletor de quantidade confirmado
        options: [
          { value: "", label: "Site", match: [] },
          { value: "1", label: "1", match: ["1"] },
          { value: "2", label: "2", match: ["2"] },
          { value: "4", label: "4", match: ["4"] }
        ]
      }
    ],
    input: ["textarea", "div[contenteditable='true']"],
    send: [
      "button[aria-label*='Submit' i]",
      "button[aria-label*='Enviar' i]",
      "button[type='submit']"
    ],
    busy: ["button[aria-label*='Stop' i]", "button[aria-label*='Parar' i]"],
    result: ["div.message-bubble", "div[class*='response']"]
  },
  {
    id: "qwen",
    name: "Qwen",
    hosts: ["chat.qwen.ai"],
    home: "https://chat.qwen.ai/",
    mode: "text",
    useDebugger: false,
    controls: [
      {
        key: "mediaType",
        label: "Saída",
        type: "pills",
        default: "text",
        options: [
          { value: "text", label: "Texto", mode: "text", match: [] },
          { value: "image", label: "Imagem", mode: "media", match: ["image", "imagem", "image generation"] },
          { value: "video", label: "Vídeo", mode: "media", match: ["video", "vídeo", "video generation"] }
        ]
      },
      {
        key: "aspect",
        label: "Proporção",
        type: "pills",
        default: "",
        options: [
          { value: "", label: "Site", match: [] },
          { value: "16:9", label: "16:9", match: ["16:9"] },
          { value: "9:16", label: "9:16", match: ["9:16"] },
          { value: "1:1", label: "1:1", match: ["1:1"] }
        ]
      }
    ],
    input: ["textarea", "div[contenteditable='true']"],
    send: ["button[aria-label*='Send' i]", "button[aria-label*='Enviar' i]", "button[type='submit']"],
    busy: ["button[aria-label*='Stop' i]", "[class*='loading']"],
    result: ["div[class*='markdown']", "div[class*='message']"]
  },
  {
    id: "generic",
    name: "Outro site (heurística)",
    hosts: [],
    home: "",
    mode: "text",
    useDebugger: false,
    controls: [
      {
        key: "mediaType",
        label: "Modo",
        type: "pills",
        default: "text",
        options: [
          { value: "text", label: "Texto", mode: "text", match: [] },
          { value: "image", label: "Mídia (img/vídeo)", mode: "media", match: [] }
        ]
      }
    ],
    input: [],
    send: [],
    busy: [],
    result: []
  }
];

function asSiteForHost(hostname) {
  const h = String(hostname || "").toLowerCase();
  for (const s of AS_SITES) {
    if (s.id === "generic") continue;
    if (s.hosts.some((x) => h === x || h.endsWith("." + x))) return s;
  }
  return AS_SITES.find((s) => s.id === "generic");
}

function asSiteById(id) {
  return AS_SITES.find((s) => s.id === id) || AS_SITES[0];
}

function asDefaultSiteOptions(site) {
  const out = {};
  for (const c of (site && site.controls) || []) {
    out[c.key] = c.default !== undefined ? c.default : (c.options && c.options[0] ? c.options[0].value : "");
  }
  return out;
}

if (typeof globalThis !== "undefined") {
  globalThis.AS_SITES = AS_SITES;
  globalThis.asSiteForHost = asSiteForHost;
  globalThis.asSiteById = asSiteById;
  globalThis.asDefaultSiteOptions = asDefaultSiteOptions;
}

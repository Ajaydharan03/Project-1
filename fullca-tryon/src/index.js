const MODEL_ID = "@cf/black-forest-labs/flux-2-dev";
const MAX_BODY_BYTES = 12 * 1024 * 1024; // 12 MB safety guard

function buildCorsHeaders(request, env) {
  const configuredOrigin = env?.ALLOWED_ORIGIN || "*";
  const reqOrigin = request.headers.get("Origin");
  const allowOrigin =
    configuredOrigin === "*"
      ? "*"
      : reqOrigin && configuredOrigin.split(",").map((s) => s.trim()).includes(reqOrigin)
        ? reqOrigin
        : configuredOrigin.split(",")[0].trim();

  return {
    "Access-Control-Allow-Origin": allowOrigin,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Device-Id",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
  };
}

function jsonResponse(payload, status, corsHeaders) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      ...corsHeaders,
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

function decodeBase64ToBlob(rawValue) {
  if (typeof rawValue !== "string" || !rawValue.trim()) {
    throw new Error("Image payload must be a non-empty base64 string or data URL.");
  }
  const trimmed = rawValue.trim();
  let mime = "image/png";
  let b64 = trimmed;

  if (trimmed.startsWith("data:")) {
    const match = trimmed.match(/^data:([^;,]+);base64,([\s\S]+)$/);
    if (!match) {
      throw new Error("Invalid data URL format; expected data:image/...;base64,...");
    }
    mime = match[1].trim().toLowerCase();
    b64 = match[2].replace(/\s+/g, "");
  } else {
    b64 = trimmed.replace(/\s+/g, "");
  }

  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  if (bytes.byteLength === 0) {
    throw new Error("Decoded image payload is empty.");
  }

  const ext = mime.includes("jpeg") || mime.includes("jpg")
    ? "jpg"
    : mime.includes("webp")
      ? "webp"
      : "png";
  return { blob: new Blob([bytes], { type: mime }), ext };
}

function uint8ToBase64(bytes) {
  let binary = "";
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return btoa(binary);
}

async function normalizeAiImage(aiResult) {
  if (!aiResult) return null;

  if (typeof aiResult === "string") {
    return aiResult.startsWith("data:") ? aiResult : `data:image/png;base64,${aiResult}`;
  }

  if (aiResult instanceof ReadableStream) {
    const buf = await new Response(aiResult).arrayBuffer();
    return `data:image/png;base64,${uint8ToBase64(new Uint8Array(buf))}`;
  }

  if (aiResult instanceof ArrayBuffer) {
    return `data:image/png;base64,${uint8ToBase64(new Uint8Array(aiResult))}`;
  }

  if (ArrayBuffer.isView(aiResult)) {
    const view = new Uint8Array(aiResult.buffer, aiResult.byteOffset, aiResult.byteLength);
    return `data:image/png;base64,${uint8ToBase64(view)}`;
  }

  const imgStr = aiResult?.image || aiResult?.result?.image;
  if (typeof imgStr === "string" && imgStr.length > 0) {
    return imgStr.startsWith("data:") ? imgStr : `data:image/png;base64,${imgStr}`;
  }

  return null;
}

export default {
  async fetch(request, env) {
    const corsHeaders = buildCorsHeaders(request, env);
    const url = new URL(request.url);
    const pathname = url.pathname.replace(/\/+$/, "") || "/";

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders });
    }

    if (pathname === "/api/tryon/usage" && request.method === "GET") {
      return jsonResponse({ used: 0, limit: 3, remaining: 3 }, 200, corsHeaders);
    }

    if (pathname === "/api/tryon/reset" && request.method === "POST") {
      return jsonResponse({ ok: true, used: 0, limit: 3, remaining: 3 }, 200, corsHeaders);
    }

    // Serve static frontend files via Workers Assets binding for non-API routes
    if (!pathname.startsWith("/api/") && request.method !== "POST" && env?.ASSETS) {
      return env.ASSETS.fetch(request);
    }

    if (request.method !== "POST") {
      return jsonResponse({ error: "Method Not Allowed. Use POST /api/tryon." }, 405, corsHeaders);
    }

    if (pathname !== "/" && pathname !== "/api/tryon") {
      return jsonResponse({ error: "Not Found. Use POST /api/tryon." }, 404, corsHeaders);
    }

    if (!env?.AI) {
      console.error(JSON.stringify({ event: "missing_ai_binding", path: pathname }));
      return jsonResponse({ error: "Workers AI binding 'AI' is not configured." }, 500, corsHeaders);
    }

    const contentLength = Number(request.headers.get("content-length") || "0");
    if (contentLength > MAX_BODY_BYTES) {
      return jsonResponse({ error: "Request payload too large (max 12 MB)." }, 413, corsHeaders);
    }

    let payload;
    try {
      payload = await request.json();
      if (!payload || typeof payload !== "object") {
        throw new Error("Body must be a JSON object.");
      }
    } catch (err) {
      return jsonResponse(
        { error: `Invalid JSON body: ${err instanceof Error ? err.message : String(err)}` },
        400,
        corsHeaders
      );
    }

    const personRaw = payload.personImage || payload.person_image || payload.input_image_0;
    const garmentRaw = payload.garmentImage || payload.garment_image || payload.input_image_1;
    if (!personRaw || !garmentRaw) {
      return jsonResponse(
        { error: "Both personImage (input_image_0) and garmentImage (input_image_1) are required." },
        400,
        corsHeaders
      );
    }

    const prompt = String(
      payload.prompt ||
        "Photorealistic editorial studio photograph of the person in input_image_0 wearing the garment from input_image_1, preserving face, pose, body proportions, and realistic fabric drape."
    ).trim();
    const width = String(Number(payload.width) || 768);
    const height = String(Number(payload.height) || 1024);
    const steps = String(Math.max(4, Math.min(50, Number(payload.steps) || 25)));

    const formData = new FormData();
    formData.append("prompt", prompt);
    formData.append("width", width);
    formData.append("height", height);
    formData.append("steps", steps);

    try {
      const person = decodeBase64ToBlob(personRaw);
      const garment = decodeBase64ToBlob(garmentRaw);
      formData.append("input_image_0", person.blob, `person.${person.ext}`);
      formData.append("input_image_1", garment.blob, `garment.${garment.ext}`);

      const extraList = Array.isArray(payload.extraImages) ? payload.extraImages : [];
      const extraKeys = ["input_image_2", "input_image_3"];
      for (let i = 0; i < extraKeys.length; i++) {
        const key = extraKeys[i];
        const raw = payload[key] || extraList[i];
        if (raw) {
          const decoded = decodeBase64ToBlob(raw);
          formData.append(key, decoded.blob, `garment_${i + 2}.${decoded.ext}`);
        }
      }
    } catch (err) {
      return jsonResponse(
        { error: err instanceof Error ? err.message : "Invalid base64 image payload." },
        400,
        corsHeaders
      );
    }

    const startMs = Date.now();
    try {
      // Serialize FormData via Response so Cloudflare Workers AI receives the multipart boundary header
      const formResponse = new Response(formData);
      const formContentType = formResponse.headers.get("content-type");

      const aiResult = await env.AI.run(MODEL_ID, {
        multipart: {
          body: formResponse.body,
          contentType: formContentType,
        },
      });

      const image = await normalizeAiImage(aiResult);
      if (!image) {
        console.error(JSON.stringify({ event: "empty_ai_image", model: MODEL_ID }));
        return jsonResponse({ error: "Workers AI returned an empty image." }, 502, corsHeaders);
      }

      console.log(
        JSON.stringify({
          event: "tryon_success",
          model: MODEL_ID,
          durationMs: Date.now() - startMs,
        })
      );
      return jsonResponse({ image }, 200, corsHeaders);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      console.error(
        JSON.stringify({
          event: "tryon_failed",
          model: MODEL_ID,
          durationMs: Date.now() - startMs,
          error: msg,
        })
      );
      return jsonResponse({ error: "Virtual try-on generation failed.", details: msg }, 502, corsHeaders);
    }
  },
};

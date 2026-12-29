import { withSupabase } from "npm:@supabase/server@1";
import { GoogleGenAI } from "npm:@google/genai";

const ai = new GoogleGenAI({
  apiKey: Deno.env.get("GEMINI_API_KEY"),
});

async function embed(texts: string[]): Promise<number[][]> {
  const res = await ai.models.embedContent({
    model: "gemini-embedding-2",
    contents: texts.map((text) => ({
      parts: [{ text }],
    })),
    config: {
      outputDimensionality: 768,
    },
  });

  return res.embeddings!.map((e) => e.values!);
}

export default {
  fetch: withSupabase(
    { auth: "publishable" },
    async (req, ctx) => {
      const { input } = await req.json();

      if (typeof input !== "string" || !input.trim()) {
        return Response.json(
          { error: "Valid input is required" },
          { status: 400 }
        );
      }

      const [embedding] = await embed([input]);

      const { error } = await ctx.supabase
        .from("demo_queries")
        .upsert({ q: input, embedding });

      if (error) {
        return Response.json(
          { error: "Failed to save embedding" },
          { status: 500 }
        );
      }

      return Response.json({ embedding });
    }
  ),
};
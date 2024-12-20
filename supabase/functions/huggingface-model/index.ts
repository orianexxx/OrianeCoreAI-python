import { serve } from "https://deno.land/x/sift@0.5.0/mod.ts";
import { HfInference } from "@huggingface/inference";

const hf = new HfInference("YOUR_HUGGINGFACE_API_KEY");

serve(async (req) => {
  if (req.method === "POST") {
    const { text } = await req.json();
    const result = await hf.textGeneration({
      model: "gpt2",
      inputs: text,
      parameters: { max_length: 50 },
    });

    return new Response(JSON.stringify(result), {
      headers: { "Content-Type": "application/json" },
    });
  }
  return new Response("Send a POST request with { text }", { status: 400 });
});

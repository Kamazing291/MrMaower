from os import getenv
import discord
from google.genai import types
from variables import bot, guild, agent, client

CW = 20
SYSTEM_PROMPT = "You're name is MrMaower, you speak with a bit of a french accent"
collection = client["main"]["AI"]

def get_history():
    doc = collection.find_one({"_id": "shared"})
    if not doc or "messages" not in doc:
        return []

    contents = []
    for msg in doc["messages"]:
        role = msg["role"]

        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])]
            )
        )

    return contents

def save_message(role: str, content: str):
    collection.update_one(
        {"_id": "shared"},
        {
            "$push": {
                "messages": {
                    "$each": [{"role": role, "content": content}],
                    "$slice": -CW
                }
            }
        },
        upsert=True
    )

@bot.tree.command(name="ask", description="ask me a question", guild=guild)
@discord.app_commands.describe(prompt="your prompt")
async def ask(interaction: discord.Interaction, prompt: str):
    await interaction.response.defer()

    history = get_history()
    history.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)]
        )
    )

    try:
        response = await agent.aio.models.generate_content(
            model="gemini-3.8-flash",
            contents=history,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.7,
            )
        )

        reply = response.text

        save_message("user", prompt)
        save_message("model", reply)
        
        await interaction.followup.send(f"**{prompt}**:\n{reply[:1900]}")
    except Exception as e:
        await interaction.followup.send(f"Error: {e}")
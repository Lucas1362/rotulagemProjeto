import google.generativeai as genai

# Coloque sua chave real aqui
genai.configure(api_key="AIzaSyAoRLk4s13LLwO140tks4D8BuWCjmzlYKE")

print("Procurando modelos disponíveis na sua conta...")
print("-" * 30)

# Isso vai listar todos os modelos que o seu computador tem permissão para usar
for m in genai.list_models():
    if 'generateContent' in m.supported_generation_methods:
        print(m.name)
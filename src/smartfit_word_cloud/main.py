import os
from pypdf import PdfReader
from wordcloud import WordCloud, STOPWORDS
import matplotlib.pyplot as plt

def extract_text_from_pdf(file_path: str) -> str:
    # Extracts text from a PDF file
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text()
    return text

def combine_texts(file_paths: list) -> str:
    # Combines text from multiple PDF files
    all_text = ""
    for path in file_paths:
        all_text += extract_text_from_pdf(path)
    return all_text

def generate_stopwords() -> set:
    # Defines custom stopwords for the word cloud
    custom_stopwords = set(STOPWORDS)
    custom_stopwords.update([
        "da", "meu", "em", "e", "você", "de", "ao", "os", 'na', 'o', '4T23', '1T23','2T23', '3T23', 'para', 'milhões',
        'resultado', 'que', 'nas', 'dos', "n", "p", "4T22", "foi", 'ano', 'Armac', '3T22', 'resultados',
        'trimestre', 'vocês', 'é', 'se', 'uma', 'um', 'não', 'companhia', 'pergunta', 'mais', 'como',
        'Então', 'nosso', 'muito', 'tem', 'está', 'eu', 'esse', 'mas', 'Obrigado', 'ponto', 'né', 'aí',
        'também', 'sobre', 'Bom dia', 'essa', 'ali', 'Bom  dia', 'isso', 'vista', 'queria entender', 'sendo',
        'bem', 'pode prosseguir', 'vem', 'pouco', 'todo', 'segundo', "ainda", "aqui", "gente", "por",
        'estão', "já", "são", 'acho', 'ele', 'quando', 'vai', 'ter', 'porque', 'ou', 'Boa tarde', 'nossa',
        'Brasil', 'unidade', 'crescimento', 'aumento', 'margem', 'aluno', 'custo', 'academia', 'plano',
        'expansão', 'nós', 'temos', 'outros', 'versus', 'sempre', 'todos', 'passando', 'outra', 'mais',
        'alguns', 'mesma', 'bom', 'média'
    ])

    return custom_stopwords

def create_word_cloud(text: str, stopwords: set) -> WordCloud:
    # Creates a word cloud from the provided text and stopwords
    return WordCloud(stopwords=stopwords, background_color='white', colormap='Blues',
                     width=1920, height=1080).generate(text)

def save_word_cloud(word_cloud: WordCloud, file_path: str) -> None:
    # Saves the generated word cloud to a file
    plt.figure(figsize=(16, 9))
    plt.imshow(word_cloud, interpolation='bilinear')
    plt.axis('off')
    plt.savefig(file_path, format='png', bbox_inches='tight')
    plt.close()

def main():
    # Ensure the output directory exists
    os.makedirs('./output', exist_ok=True)

    file_paths = [
        './static/Transcrição 1T23.pdf',
        './static/Transcrição 2T23.pdf',
        './static/Transcrição 3T23.pdf',
        './static/Transcrição 4T23.pdf'
    ]

    text = combine_texts(file_paths)
    stopwords = generate_stopwords()
    word_cloud = create_word_cloud(text, stopwords)
    save_word_cloud(word_cloud, './output/word_cloud.png')

if __name__ == "__main__":
    main()

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Host 0.0.0.0 permite acesso de outros PCs na mesma rede local, se desejar
    app.run(debug=True, host='0.0.0.0', port=5000)
try:
    from ui.screens.ai_assistant import AIAssistantScreen
    print("Import successful!")
except ImportError as e:
    print(f"Import failed: {e}")
    import traceback
    traceback.print_exc()

# Gap benchmark cases: S* run in <bench dir>/corpora, V* in <bench dir>/vscode.
# Override the binaries with RG_BIN / FANG_BIN.
import os
RG = os.environ.get('RG_BIN', 'rg')
FANG = os.path.abspath(os.environ.get('FANG_BIN', os.path.join(os.path.dirname(__file__), '..', '..', '..', 'fang')))
LIT32 = 'createTextModel|ITextModel|TextModelService|IEditorService|IInstantiationService|DisposableStore|Emitter|CancellationToken|ICodeEditor|IModelService|IConfigurationService|IWorkbenchLayoutService|IContextKeyService|ICommandService|INotificationService|IFileService|ILogService|IStorageService|IThemeService|IKeybindingService|registerAction2|RunOnceScheduler|MutableDisposable|DisposableMap|Event\\.None|URI\\.file|onDidChange|IQuickInputService|IProgressService|ILabelService|IOpenerService|IExtensionService'
CASES = [
  # id, corpus dir, args (same for both tools)
  ('S1', 'corpora', "'Sherlock Holmes' big.txt"),
  ('S2', 'corpora', "-i 'Sherlock Holmes' big.txt"),
  ('S3', 'corpora', "'Sherlock Holmes|John Watson|Irene Adler|Inspector Lestrade|Professor Moriarty' big.txt"),
  ('S4', 'corpora', "-n 'Sherlock Holmes' big.txt"),
  ('S5', 'corpora', "'\\b\\w{10,}\\b' big.txt"),
  ('S6', 'corpora', "-P '(?<=Mr\\.\\s)Holmes' big.txt"),
  ('V1', 'vscode', "createTextModel ."),
  ('V2', 'vscode', "-n -i 'createtextmodel' ."),
  ('V3', 'vscode', "--files ."),
  ('V4', 'vscode', "'" + LIT32 + "' ."),
  ('V5', 'vscode', "'\\b\\w{10,}\\b' ."),
  ('V6', 'vscode', "-P '(?<=export interface )\\w+' ."),
]

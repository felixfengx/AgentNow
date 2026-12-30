import { spawn, spawnSync, type ChildProcess } from 'node:child_process'
import { join } from 'node:path'
import { app, BrowserWindow, shell } from 'electron'

/** 后端监听地址，和 backend/.env.example 里的 PORT 保持一致 */
export const BACKEND_HOST = '127.0.0.1'
export const BACKEND_PORT = 8765

let backendProcess: ChildProcess | null = null
let backendStopped = false

/** 开发时后端目录是项目根目录下的 backend/ */
function getBackendDir(): string {
  if (app.isPackaged) {
    // 打包后的位置取决于后续的打包配置，这里先约定放在 resources/backend
    return join(process.resourcesPath, 'backend')
  }
  return join(app.getAppPath(), 'backend')
}

/**
 * 启动 Python 后端：在 backend 目录执行
 *   uv run uvicorn app.main:app --port 8765
 */
function startBackend(): void {
  if (backendProcess) return
  const isWindows = process.platform === 'win32'

  backendProcess = spawn(
    'uv',
    ['run', 'uvicorn', 'app.main:app', '--host', BACKEND_HOST, '--port', String(BACKEND_PORT)],
    {
      cwd: getBackendDir(),
      // Windows 上 uv 可能是 .cmd 脚本，必须经过 shell 才能找到并执行
      shell: isWindows,
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...process.env, PYTHONUNBUFFERED: '1', PYTHONIOENCODING: 'utf-8' }
    }
  )

  backendProcess.stdout?.on('data', (data: Buffer) => {
    process.stdout.write(`[backend] ${data.toString()}`)
  })
  backendProcess.stderr?.on('data', (data: Buffer) => {
    // uvicorn 的日志默认输出到 stderr
    process.stdout.write(`[backend] ${data.toString()}`)
  })
  backendProcess.on('error', (err) => {
    console.error('[backend] 启动失败，请确认已安装 uv 并执行过 uv sync：', err)
  })
  backendProcess.on('exit', (code, signal) => {
    console.log(`[backend] 已退出 code=${code} signal=${signal}`)
    backendProcess = null
  })
}

/**
 * 关闭后端。Windows 下 uv 会再拉起 python/uvicorn 子进程，
 * 必须用 taskkill /T 杀掉整棵进程树，否则端口会被占用。
 */
function stopBackend(): void {
  if (backendStopped) return
  backendStopped = true
  const child = backendProcess
  backendProcess = null
  if (!child || child.pid === undefined || child.exitCode !== null) return

  if (process.platform === 'win32') {
    spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], {
      windowsHide: true,
      stdio: 'ignore'
    })
  } else {
    child.kill('SIGTERM')
  }
}

function createWindow(): void {
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    show: false,
    autoHideMenuBar: true,
    title: 'logi-agent',
    webPreferences: {
      preload: join(__dirname, '../preload/index.mjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  })

  win.on('ready-to-show', () => win.show())

  // 外部链接交给系统浏览器打开
  win.webContents.setWindowOpenHandler(({ url }) => {
    void shell.openExternal(url)
    return { action: 'deny' }
  })

  if (!app.isPackaged && process.env['ELECTRON_RENDERER_URL']) {
    void win.loadURL(process.env['ELECTRON_RENDERER_URL'])
  } else {
    void win.loadFile(join(__dirname, '../renderer/index.html'))
  }
}

app.whenReady().then(() => {
  startBackend()
  createWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit()
})

app.on('before-quit', () => stopBackend())
app.on('will-quit', () => stopBackend())
process.on('exit', () => stopBackend())

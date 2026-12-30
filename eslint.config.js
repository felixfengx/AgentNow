import js from '@eslint/js'
import { defineConfig, globalIgnores } from 'eslint/config'
import tseslint from 'typescript-eslint'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import prettier from 'eslint-config-prettier'
import globals from 'globals'

export default defineConfig([
  globalIgnores(['out/**', 'dist/**', 'node_modules/**', 'backend/**']),
  {
    files: ['**/*.{ts,tsx,js}'],
    extends: [js.configs.recommended, tseslint.configs.recommended],
    languageOptions: {
      ecmaVersion: 2022,
      globals: { ...globals.browser, ...globals.node }
    }
  },
  {
    files: ['src/renderer/**/*.{ts,tsx}'],
    extends: [reactHooks.configs.flat.recommended, reactRefresh.configs.vite]
  },
  {
    // shadcn 生成的组件会同时导出 variants 常量，属于官方写法
    files: ['src/renderer/src/components/ui/**/*.tsx'],
    rules: { 'react-refresh/only-export-components': 'off' }
  },
  {
    // assistant-ui 组件库的源码会同时导出辅助函数
    files: ['src/renderer/src/components/chat/assistant-ui/**/*.tsx'],
    rules: {
      'react-refresh/only-export-components': 'off',
      'no-empty': ['error', { allowEmptyCatch: true }]
    }
  },
  prettier
])

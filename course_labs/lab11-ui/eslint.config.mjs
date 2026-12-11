import js from '@eslint/js';
import globals from 'globals';

export default [
  { ignores: ['node_modules/', 'evidence/', 'coverage/'] },
  {
    files: ['**/*.js'],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'script',
      globals: { ...globals.browser, module: 'readonly' },
    },
    rules: {
      ...js.configs.recommended.rules,

      // Кодын чанар
      'no-unused-vars': ['error', { args: 'all', caughtErrors: 'all' }],
      'no-var': 'error',
      'prefer-const': 'error',
      eqeqeq: 'error',
      'consistent-return': 'error',
      'no-param-reassign': 'error',
      'no-use-before-define': ['error', { functions: false }],

      // Аюулгүй байдал
      'no-eval': 'error',
      'no-implied-eval': 'error',
      'no-new-func': 'error',
      'no-script-url': 'error',
      'no-alert': 'error',
      'no-restricted-properties': [
        'error',
        { property: 'innerHTML', message: 'XSS эрсдэлтэй. textContent эсвэл DOM API ашиглана уу.' },
        { property: 'outerHTML', message: 'XSS эрсдэлтэй. DOM API ашиглана уу.' },
      ],
      'no-restricted-syntax': [
        'error',
        {
          selector: "CallExpression[callee.property.name='insertAdjacentHTML']",
          message: 'XSS эрсдэлтэй. DOM API ашиглана уу.',
        },
      ],
    },
  },
  {
    files: ['**/*.test.js'],
    languageOptions: {
      sourceType: 'commonjs',
      globals: { ...globals.node, ...globals.jest },
    },
  },
];

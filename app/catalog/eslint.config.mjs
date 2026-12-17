import js from '@eslint/js';
import globals from 'globals';

export default [
  {
    files: ['**/*.js'],
    rules: {
      ...js.configs.recommended.rules,
      'no-unused-vars': ['error', { args: 'all', caughtErrors: 'all' }],
      'no-var': 'error',
      'prefer-const': 'error',
      eqeqeq: 'error',
    },
    languageOptions: { globals: globals.node },
  },
  {
    files: ['community.js'],
    languageOptions: { globals: globals.browser },
  },
  {
    files: ['**/*.test.js'],
    languageOptions: { globals: globals.jest },
  },
];

# Engineering References

Patent Braker's executable source and tests define product behavior. The primary sources below provide external context for APIs, platform mechanisms, security controls, accessibility review, and packaging practices. They are references, not claims of formal conformance or certification.

## OpenAI platform

- [Responses API guide](https://developers.openai.com/api/docs/guides/responses)
- [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Web search tool guide](https://developers.openai.com/api/docs/guides/tools-web-search)
- [Data controls in the OpenAI platform](https://developers.openai.com/api/docs/guides/your-data)
- [OpenAI Python SDK](https://github.com/openai/openai-python)

Provider capabilities, model access, retention, pricing, quotas, and terms can change. Operators must review the current provider documentation and their account configuration before sending confidential matter.

## Python and packaging

- [Python virtual environments tutorial](https://docs.python.org/3/tutorial/venv.html)
- [`venv` standard-library reference](https://docs.python.org/3/library/venv.html)
- [Installing Python modules](https://docs.python.org/3/installing/index.html)
- [Python Packaging User Guide](https://packaging.python.org/)

## Web application security

- [OWASP CSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
- [OWASP Cross-Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
- [OWASP Server-Side Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

The application uses a deliberately narrow single-user loopback boundary. OWASP references help review individual controls but do not transform the product into a remote multi-user service.

## Accessibility

- [Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/)
- [How to Meet WCAG 2.2](https://www.w3.org/WAI/WCAG22/quickref/)
- [Understanding WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/)

The repository includes keyboard, focus, wrapping, reduced-motion, breakpoint, and zoom-oriented tests. It does not claim WCAG conformance without a complete conformance evaluation.

## Patent-source and professional verification

- [USPTO Patent Public Search](https://ppubs.uspto.gov/pubwebapp/)
- [USPTO Manual of Patent Examining Procedure](https://www.uspto.gov/web/offices/pac/mpep/index.html)
- [WIPO PATENTSCOPE](https://patentscope.wipo.int/)

These official sources support independent verification. Patent Braker's evidence workspace and model-backed output do not replace a professional search, jurisdiction-specific legal analysis, or review of the complete record.

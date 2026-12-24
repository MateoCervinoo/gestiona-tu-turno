# Contexto de operación y cuentas locales

Confirmado en la ampliación de Fase 2.5. La aplicación conserva la preferencia en la cuenta y la selección en la sesión Django. La autorización consulta concesiones vigentes, perfil y alcance en PostgreSQL. La marca interna única de cuenta ficticia impide adoptar por coincidencia una cuenta preexistente. El comando transaccional se restringe al módulo local con habilitación explícita. La autenticación rápida usa authenticate y login, con protección CSRF y contraseña provista al backend.

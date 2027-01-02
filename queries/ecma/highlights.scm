; extends

; Only construction uses type ink. Leave new.target and property names alone.
((new_expression "new" @keyword.operator.new)
  (#set! priority 131))

; A built-in such as Error is a constructor here, even with a builtin capture.
((new_expression constructor: (identifier) @constructor)
  (#set! priority 131))

; Override generic exit captures that group throw with return at priority 130.
((throw_statement "throw" @keyword.throw)
  (#set! priority 131))

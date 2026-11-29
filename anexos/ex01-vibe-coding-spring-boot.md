# Exercício 1 — Versão vibe coding (evidência)

Código gerado pela IA na versão vibe coding do Exercício 1, para comparação com a versão spec-first (`src/main.py`). Não faz parte do build do projeto — é evidência de comparação.

**Prompt pedido para a IA:** "Faz um endpoint POST /entregas que recebe origem, destino e horário e salva no banco, retornando o id."

**Observação:** a IA assumiu Spring Boot/Java sem que a stack fosse informada, e escreveu: "Assumi Spring Boot com Spring Data JPA. Se o seu projeto usar outra stack, me avisa que eu adapto."

## Entidade

```java
@Entity
@Table(name = "entregas")
public class Entrega {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String origem;

    @Column(nullable = false)
    private String destino;

    @Column(nullable = false)
    private LocalDateTime horario;

    // getters e setters
}
```

## Repository

```java
public interface EntregaRepository extends JpaRepository<Entrega, Long> {}
```

## DTOs

```java
public record EntregaRequest(
    @NotBlank String origem,
    @NotBlank String destino,
    @NotNull LocalDateTime horario
) {}

public record EntregaResponse(Long id) {}
```

## Controller

```java
@RestController
@RequestMapping("/entregas")
public class EntregaController {

    private final EntregaRepository repository;

    public EntregaController(EntregaRepository repository) {
        this.repository = repository;
    }

    @PostMapping
    public ResponseEntity<EntregaResponse> criar(@RequestBody @Valid EntregaRequest request) {
        Entrega entrega = new Entrega();
        entrega.setOrigem(request.origem());
        entrega.setDestino(request.destino());
        entrega.setHorario(request.horario());

        Entrega salva = repository.save(entrega);

        return ResponseEntity
            .status(HttpStatus.CREATED)
            .body(new EntregaResponse(salva.getId()));
    }
}
```

## Exemplo de chamada

```json
POST /entregas
{
  "origem": "Rio de Janeiro",
  "destino": "São Paulo",
  "horario": "2026-12-01T14:30:00"
}
```

Resposta (201):

```json
{ "id": 1 }
```

## Dependências mencionadas pela IA

`spring-boot-starter-validation` (para o `@Valid` funcionar), `spring-boot-starter-data-jpa` e o driver do banco.

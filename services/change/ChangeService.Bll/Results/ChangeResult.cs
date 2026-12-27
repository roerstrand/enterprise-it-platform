using ChangeService.Bll.Dtos;

namespace ChangeService.Bll.Results;

public sealed record ChangeResult(ChangeResultStatus Status, ChangeDto? Change = null);

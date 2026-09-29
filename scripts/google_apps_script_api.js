/**
 * Google Apps Script - API de Licenciamento & Gerenciamento de Chaves
 * Dofus Craft Analyzer
 * 
 * INSTRUÇÕES DE INSTALAÇÃO:
 * 1. Crie uma nova planilha no seu Google Drive: "Dofus Analyzer - Gerenciador de Licenças".
 * 2. Na planilha, clique em: Extensões > Apps Script.
 * 3. Cole todo este código no editor (substituindo o Código.gs original) e salve (Ctrl+S).
 * 4. Clique no botão azul no topo: "Implantar" > "Nova implantação".
 * 5. Tipo: "Aplicativo da Web".
 *    - Descrição: "API de Licenças v1"
 *    - Executar como: "Eu" (seu e-mail)
 *    - Quem pode acessar: "Qualquer pessoa" (Anyone)
 * 6. Clique em "Implantar" e autorize as permissões da sua conta do Google.
 * 7. Copie o link gerado (termina com /exec) e cole no seu aplicativo!
 */

function setupSheetIfNeeded(sheet) {
  if (sheet.getLastRow() === 0) {
    sheet.appendRow([
      "Chave",
      "Cliente",
      "Dias",
      "Data Criacao",
      "HWID Vinculado",
      "Data Ativacao",
      "Data Expiracao",
      "Status",
      "Observacoes"
    ]);
    sheet.getRange(1, 1, 1, 9).setFontWeight("bold").setBackground("#1E293B").setFontColor("#FFFFFF");
    sheet.setFrozenRows(1);
  }
}

function doPost(e) {
  try {
    var rawData = e.postData ? e.postData.contents : "{}";
    var params = JSON.parse(rawData);
    var action = (params.action || "verify").toLowerCase();
    var key = (params.key || "").trim().toUpperCase();
    var hwid = (params.hwid || "").trim();

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName("Licencas") || ss.getActiveSheet();
    setupSheetIfNeeded(sheet);

    // Ação administrativa: Adicionar chaves geradas diretamente via API
    if (action === "admin_add_keys") {
      var keysList = params.keys || [];
      var added = 0;
      var todayStr = Utilities.formatDate(new Date(), "GMT-3", "yyyy-MM-dd");

      for (var k = 0; k < keysList.length; k++) {
        var item = keysList[k];
        var itemKey = (item.key || "").trim().toUpperCase();
        if (itemKey) {
          sheet.appendRow([
            itemKey,
            item.cliente || "Disponível",
            parseInt(item.dias, 10) || 30,
            todayStr,
            "", // HWID Vinculado (preenchido no 1º uso)
            "", // Data Ativação
            "", // Data Expiração
            "Ativa",
            item.observacoes || "Gerado automaticamente"
          ]);
          added++;
        }
      }
      return jsonResponse({
        status: "SUCCESS",
        message: added + " chave(s) adicionada(s) à planilha com sucesso!"
      });
    }

    if (!key) {
      return jsonResponse({ status: "INVALID_KEY", message: "Chave não fornecida." });
    }

    var data = sheet.getDataRange().getValues();
    var foundRowIndex = -1;
    var rowData = null;

    for (var i = 1; i < data.length; i++) {
      if (String(data[i][0]).trim().toUpperCase() === key) {
        foundRowIndex = i + 1; // Linhas no Sheets são 1-indexed
        rowData = data[i];
        break;
      }
    }

    if (foundRowIndex === -1) {
      return jsonResponse({
        status: "INVALID_KEY",
        message: "Chave de licença não encontrada ou não cadastrada."
      });
    }

    var cliente = String(rowData[1] || "Cliente");
    var totalDias = parseInt(rowData[2], 10) || 30;
    var boundHWID = String(rowData[4] || "").trim();
    var dataAtivacao = rowData[5];
    var dataExpiracao = rowData[6];
    var currentStatus = String(rowData[7] || "Ativa").trim();

    // 1. Verificação de Bloqueio Manual
    if (currentStatus.toLowerCase() === "bloqueada" || currentStatus.toLowerCase() === "revogada") {
      return jsonResponse({
        status: "REVOKED",
        message: "Esta assinatura foi bloqueada pelo administrador."
      });
    }

    var now = new Date();

    // 2. Ação de Ativação / Vinculação inicial
    if (action === "activate") {
      if (!boundHWID) {
        // Primeiro uso: Vincula o HWID e calcula as datas
        boundHWID = hwid;
        var expDate = new Date(now.getTime() + (totalDias * 24 * 60 * 60 * 1000));
        
        sheet.getRange(foundRowIndex, 5).setValue(boundHWID);
        sheet.getRange(foundRowIndex, 6).setValue(Utilities.formatDate(now, "GMT-3", "yyyy-MM-dd HH:mm:ss"));
        sheet.getRange(foundRowIndex, 7).setValue(Utilities.formatDate(expDate, "GMT-3", "yyyy-MM-dd HH:mm:ss"));
        sheet.getRange(foundRowIndex, 8).setValue("Ativa");

        return jsonResponse({
          status: "ACTIVE",
          client_name: cliente,
          days_remaining: totalDias,
          expires_at: expDate.toISOString(),
          message: "Chave vinculada e ativada com sucesso neste computador!"
        });
      } else if (boundHWID !== hwid) {
        return jsonResponse({
          status: "HWID_MISMATCH",
          message: "Esta chave já está vinculada a outro computador (" + boundHWID.substring(0, 12) + "...). Contate o suporte para redefinição."
        });
      }
    }

    // 3. Verificação Contínua (Verify)
    if (boundHWID && boundHWID !== hwid) {
      return jsonResponse({
        status: "HWID_MISMATCH",
        message: "HWID incompatível com o cadastro original desta chave."
      });
    }

    // Se a chave nunca foi ativada ainda (sem HWID vinculado)
    if (!boundHWID) {
      return jsonResponse({
        status: "NOT_ACTIVATED",
        client_name: cliente,
        days_remaining: totalDias,
        message: "Chave válida, pronta para ser ativada."
      });
    }

    // Checagem de expiração por data
    var expDateObj = dataExpiracao ? new Date(dataExpiracao) : null;
    if (!expDateObj || isNaN(expDateObj.getTime())) {
      expDateObj = new Date(now.getTime() + (totalDias * 24 * 60 * 60 * 1000));
    }

    var diffMs = expDateObj.getTime() - now.getTime();
    var daysRemaining = Math.max(0, Math.ceil(diffMs / (1000 * 60 * 60 * 24)));

    if (diffMs <= 0) {
      sheet.getRange(foundRowIndex, 8).setValue("Expirada");
      return jsonResponse({
        status: "EXPIRED",
        client_name: cliente,
        days_remaining: 0,
        expires_at: expDateObj.toISOString(),
        message: "Sua assinatura expirou. Renove para continuar utilizando todos os recursos."
      });
    }

    return jsonResponse({
      status: "ACTIVE",
      client_name: cliente,
      days_remaining: daysRemaining,
      expires_at: expDateObj.toISOString(),
      message: "Assinatura ativa e regular."
    });

  } catch (error) {
    return jsonResponse({
      status: "ERROR",
      message: "Erro no servidor de autenticação: " + error.toString()
    });
  }
}

function doGet(e) {
  return ContentService.createTextOutput(JSON.stringify({
    status: "ONLINE",
    service: "Dofus Craft Analyzer License Server",
    timestamp: new Date().toISOString()
  })).setMimeType(ContentService.MimeType.JSON);
}

function jsonResponse(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
